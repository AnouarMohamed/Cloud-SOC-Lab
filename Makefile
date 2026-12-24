CORE_LAB_HOSTS := fw-nips,siem,srv-ad,u3,s1,s2

.PHONY: help start start-core check-core stop kill-switch dashboard

help:
	@printf "%s\n" "Read docs/phase-1.md for setup and verification." \
	  "make start / make stop   Use LAB_ACCOUNT_ID and optionally LAB_REGION or LAB_HOSTS." \
	  "make start-core   Start the six Windows, web, and telemetry hosts." \
	  "make check-core   Verify private access, domain trust, and Wazuh ingestion." \
	  "make dashboard    Open the private Wazuh tunnel on port 8443."

start stop:
	@./scripts/lab-power $@

start-core:
	@LAB_HOSTS="$(CORE_LAB_HOSTS)" ./scripts/lab-power start

check-core:
	@./scripts/check-core

dashboard:
	@bash -eu -o pipefail -c '\
	  export PATH="$$PWD/.local/bin:$$PATH"; \
	  export LAB_ACCOUNT_ID="$${LAB_ACCOUNT_ID:-$$(cat .local/account-id)}"; \
	  port="$${DASHBOARD_PORT:-8443}"; \
	  [[ "$$port" =~ ^[0-9]{1,5}$$ ]] && (( 10#$$port >= 1024 && 10#$$port <= 65535 )) \
	    || { printf "%s\n" "DASHBOARD_PORT must be between 1024 and 65535." >&2; exit 2; }; \
	  source scripts/lib/lab-ssm.sh; \
	  siem=$$(find_host siem); \
	  printf "https://127.0.0.1:%s/app/dashboards#/view/secucorp-soc-overview\n" "$$port"; \
	  exec aws ssm start-session "$${aws_args[@]}" --target "$$siem" \
	    --document-name AWS-StartPortForwardingSession \
	    --parameters "$$(jq -nc --arg port "$$port" "{portNumber:[\"443\"],localPortNumber:[\$$port]}")"'

kill-switch:
	@printf "%s\n" "Unavailable until the attacker subnet is provisioned." >&2
	@exit 1
