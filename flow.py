"""Modeled on jkropko/contrans2026 flow.py. User-triggered, versioned data release."""
from prefect import flow, task
from src.extract import pull
from src.transform import transform
from src.load import load

extract_annotations = task(pull, name="fetch source annotations", retries=2, retry_delay_seconds=5)


@task(name="check relationships")
def validate(raw):
    return {k: len(v) for k, v in transform(raw).items()}


publish = task(load, name="load PostgreSQL")


@flow(name="wildlife-atlas", log_prints=True)
def wildlife_flow():
    raw = extract_annotations()
    print(validate(raw))
    print(publish(raw))


if __name__ == "__main__":
    wildlife_flow()
