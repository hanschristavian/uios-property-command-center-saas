PYTHON ?= $(shell if [ -x .venv/bin/python ]; then echo .venv/bin/python; else echo python3; fi)

.PHONY: boot-check test seed-demo verify pilot-check saas-boot-check saas-health-check saas-health-strict docker-build-health localization-check localization-export staging-drill monitoring-alert-drill mfa-recovery-drill paid-pilot-gate-check dev reset-db

boot-check:
	./scripts/dev_boot_check.sh

test:
	PYTHONPATH=packages/property_core:apps/api $(PYTHON) -m unittest discover -s packages/property_core/tests -v
	PYTHONPATH=packages/property_core:apps/api $(PYTHON) -m unittest discover -s apps/api/app/tests -v

seed-demo:
	PYTHONPATH=packages/property_core:apps/api $(PYTHON) scripts/dev_seed_demo_data.sh

verify:
	./scripts/verify_all.sh

pilot-check:
	./scripts/pilot_readiness_check.sh

saas-boot-check:
	PYTHONDONTWRITEBYTECODE=1 $(PYTHON) scripts/saas_boot_check.py

saas-health-check:
	PYTHONDONTWRITEBYTECODE=1 $(PYTHON) scripts/saas_runtime_health_check.py --output results/health/saas_runtime_health_latest.json

saas-health-strict:
	PYTHONDONTWRITEBYTECODE=1 $(PYTHON) scripts/saas_runtime_health_check.py --strict --output results/health/saas_runtime_health_latest.json

docker-build-health:
	./scripts/docker_build_health_check.sh

localization-check:
	PYTHONDONTWRITEBYTECODE=1 $(PYTHON) scripts/localization_check.py

localization-export:
	PYTHONDONTWRITEBYTECODE=1 $(PYTHON) scripts/export_indonesian_review_bundle.py

staging-drill:
	PYTHONDONTWRITEBYTECODE=1 $(PYTHON) scripts/staging_deployment_drill.py

monitoring-alert-drill:
	PYTHONDONTWRITEBYTECODE=1 $(PYTHON) scripts/monitoring_alert_drill.py

mfa-recovery-drill:
	PYTHONDONTWRITEBYTECODE=1 $(PYTHON) scripts/mfa_recovery_drill.py

paid-pilot-gate-check:
	PYTHONDONTWRITEBYTECODE=1 $(PYTHON) scripts/paid_pilot_gate_check.py

dev:
	docker compose up --build

reset-db:
	./scripts/dev_reset_db.sh
