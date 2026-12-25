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


async def serve(poll_interval: float = 1.0):
    settings.validate()
    memory = MemoryStore(settings.database_path)
    recovered = memory.recover_interrupted()
    if recovered:
        logger.warning("Requeued %s interrupted job(s)", recovered)
    runtime = AgentRuntime(memory)
    logger.info("Worker started; polling persistent job queue")
    while True:
        task = memory.claim_next()
        if task is None:
            await asyncio.sleep(poll_interval)
            continue
        logger.info("Claimed task %s for engine %s", task.id, task.engine)
        try:
            await runtime.execute(task)
        except ProviderUnavailable:
            logger.exception("Task %s failed", task.id)


def main():
    parser = argparse.ArgumentParser(description="DigiSone AI Studio durable job worker")
    parser.add_argument("--poll-interval", type=float, default=1.0)
    args = parser.parse_args()
    if not 0.1 <= args.poll_interval <= 30:
        parser.error("--poll-interval must be between 0.1 and 30 seconds")
    asyncio.run(serve(args.poll_interval))


if __name__ == "__main__":
    main()
