include .env
export $(shell sed 's/=.*//' .env)

.PHONY: bootstrap create-buckets deploy-tools seed run-api run-ui clean

bootstrap: create-buckets deploy-tools

create-buckets: 
	./scripts/create_buckets.sh

deploy-tools:
	./scripts/deploy_lambda_tools.sh

seed:
	./scripts/seed_samples.sh

run-api:
	UVICORN_WORKERS=1 uvicorn app.api.main:app --reload --port 8000

run-ui:
	streamlit run app/ui/streamlit_app.py

clean:
	find . -name "*.pyc" -delete
	find . -name "__pycache__" -delete
