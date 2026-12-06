.PHONY: test guards

test: ## run the tests
	python3 -m unittest discover -s tests

guards: ## switch each guard off in a copy and see that a test fails
	python3 tests/check_guards.py
