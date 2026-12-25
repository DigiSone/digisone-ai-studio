import pytest
from app.agents.planner import plan_task

def test_routes_image_request():
    engine,plan=plan_task("Create a product image")
    assert engine=="image-factory" and len(plan)==3

def test_explicit_engine(): assert plan_task("Do work","seo-engine")[0]=="seo-engine"

def test_unknown_engine():
    with pytest.raises(ValueError): plan_task("Do work","bad-engine")
