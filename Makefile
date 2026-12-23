CORE_LAB_HOSTS := fw-nips,siem,srv-ad,u3,s1,s2

.PHONY: help start start-core check-core stop kill-switch

help:
	@printf "%s\n" "Read docs/phase-1.md for setup and verification." \
	  "make start / make stop   Use LAB_ACCOUNT_ID and optionally LAB_REGION or LAB_HOSTS." \
	  "make start-core   Start the six Windows, web, and telemetry hosts." \
	  "make check-core   Verify private access, domain trust, and Wazuh ingestion."

start stop:
	@./scripts/lab-power $@

start-core:
	@LAB_HOSTS="$(CORE_LAB_HOSTS)" ./scripts/lab-power start

check-core:
	@./scripts/check-core

kill-switch:
	@printf "%s\n" "Unavailable until the attacker subnet is provisioned." >&2
	@exit 1
