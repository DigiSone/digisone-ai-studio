import argparse
import asyncio
import logging

from app.agents.runtime import AgentRuntime
from app.config import settings
from app.memory.store import MemoryStore
from app.providers.router import ProviderUnavailable

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger("digisone.worker")


async def heartbeat_loop(memory: MemoryStore, task_id: str, lease_token: str, interval: float):
    while True:
        await asyncio.sleep(interval)
        if not memory.heartbeat(task_id, lease_token):
            logger.warning("Worker lease was lost for task %s", task_id)
            return


async def serve(poll_interval: float = 1.0, recovery_after_seconds: int = 300):
    settings.validate()
    memory = MemoryStore(settings.database_path)
    recovered = memory.recover_interrupted(recovery_after_seconds)
    if recovered:
        logger.warning("Requeued %s stale job(s)", recovered)
    runtime = AgentRuntime(memory)
    logger.info("Worker started; polling persistent job queue")
    while True:
        task = memory.claim_next()
        if task is None:
            await asyncio.sleep(poll_interval)
            continue
        lease_token = memory.get_lease_token(task.id)
        if not lease_token:
            logger.error("Could not obtain lease token for task %s", task.id)
            continue
        logger.info("Claimed task %s for engine %s", task.id, task.engine)
        heartbeat = asyncio.create_task(
            heartbeat_loop(
                memory, task.id, lease_token,
                max(5, recovery_after_seconds / 3),
            )
        )
        try:
            await runtime.execute(task, lease_token)
        except ProviderUnavailable:
            logger.exception("Task %s failed because its provider was unavailable", task.id)
        except Exception:
            # A single unexpected task defect must not terminate the worker loop.
            # AgentRuntime has already persisted the task as failed.
            logger.exception("Unexpected execution error for task %s", task.id)
        finally:
            heartbeat.cancel()
            try:
                await heartbeat
            except asyncio.CancelledError:
                pass


def main():
    parser = argparse.ArgumentParser(description="DigiSone AI Studio durable job worker")
    parser.add_argument("--poll-interval", type=float, default=1.0)
    parser.add_argument("--recovery-after-seconds", type=int, default=300)
    args = parser.parse_args()
    if not 0.1 <= args.poll_interval <= 30:
        parser.error("--poll-interval must be between 0.1 and 30 seconds")
    if not 60 <= args.recovery_after_seconds <= 86400:
        parser.error("--recovery-after-seconds must be between 60 and 86400")
    asyncio.run(serve(args.poll_interval, args.recovery_after_seconds))


if __name__ == "__main__":
    main()
