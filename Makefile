# Source: https://grski.pl/tooling
PATH  := $(PATH)
SHELL := /bin/bash
FILEPATH ?= ./
BRANCH ?= $(shell git rev-parse --abbrev-ref HEAD)

UI_FILES := $(wildcard cider/ui/*.ui)
PY_FILES := $(UI_FILES:.ui=.py)

# Run tools and only print their output without modifying anything
flake:
	@poetry run flake8 -v $(FILEPATH)

isort:
	@poetry run isort --check-only --diff $(FILEPATH)

bandit:
	@poetry run bandit -x './styles/*' -c "pyproject.toml" -r $(FILEPATH)

black:
	@poetry run black --check $(FILEPATH)

line-separators:
	git ls-files --eol | grep crlf && exit 1 || true

autoflake:
	@poetry run autoflake $(FILEPATH)

# Run tools and modify files in place
black-inplace:
	@poetry run black $(FILEPATH)

isort-inplace:
	@poetry run isort $(FILEPATH)

autoflake-inplace:
	@poetry run autoflake --in-place $(FILEPATH)

fix-line-separators:
    # Source: https://stackoverflow.com/questions/15641259/how-to-normalize-working-tree-line-endings-in-git
	git config core.autocrlf input && git add --renormalize $(FILEPATH)

# Other tools and combined tools
bumpversion:
	bumpversion --message '[skip ci] Bump version: {current_version} → {new_version}' --list --verbose $(part)

pyuic:
	@poetry run pyside6-uic --from-imports $$FILEPATH -o $${FILEPATH%.ui}.py

pyuic-all: $(PY_FILES)

%.py: %.ui
	@echo "Generating $@ from $<"
	@$(MAKE) --no-print-directory pyuic FILEPATH=$<

todo:
	@jira_ticket=$$(echo $(BRANCH) | grep -oE '[A-Z]+-[0-9]+'); \
	if [ -z "$$jira_ticket" ]; then \
		echo "No JIRA ticket found in branch name $$BRANCH. Please use a branch name that contains a JIRA ticket (e.g. 'CS-123')."; \
	elif grep -rE "TODO.*$$jira_ticket\b" --exclude-dir={dist,iocs,iocData} ./*; then \
			echo "❌ Found TODOs tied to this branch ($$jira_ticket). Clean them up before continuing."; \
			exit 1; \
	else \
		echo "✅ No TODOs with $$jira_ticket found."; \
	fi

linters:
	make flake
	make isort
	make bandit
	make black
	make line-separators
	make todo

format-inplace:
	make black-inplace
	make autoflake-inplace
	make isort-inplace
	make fix-line-separators