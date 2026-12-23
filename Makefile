.PHONY: help start stop kill-switch

help:
	@printf '%s\n' 'Phase 0: documentation only. Read docs/plan.md and docs/progress.md.'

start stop kill-switch:
	@printf '%s\n' 'Unavailable in phase 0: no AWS action performed. See docs/progress.md.' >&2
	@exit 1
