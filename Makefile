.PHONY: help start stop kill-switch

help:
	@printf "%s\n" "Read docs/phase-1.md for setup and verification." \
	  "make start / make stop   Use LAB_ACCOUNT_ID and optionally LAB_REGION or LAB_HOSTS." \
	  "make start LAB_HOSTS=fw-nips,siem,s1,u1   Start the web and Linux telemetry hosts."

start stop:
	@./scripts/lab-power $@

kill-switch:
	@printf "%s\n" "Unavailable until the attacker subnet is provisioned." >&2
	@exit 1
