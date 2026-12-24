.PHONY: help clean dev docs package test buildjs devjs translate buildlang

help:
	@echo "This project assumes that an active Python virtualenv is present."
	@echo "The following make targets are available:"
	@echo "  dev        install all deps for dev environment"
	@echo "  clean      remove all old packages"
	@echo "  test       run tests"
	@echo "  buildjs    Build the JS project"
	@echo "  deploy     Configure the PyPi config file in CI"
	@echo "  package    Build the Project"
	@echo "  translate  Build/update the translation files"
	@echo "  buildlang  Compile the Django translation files"
	@echo "  devjs      Dev server for the JS project"

clean:
	rm -rf dist/*
	rm -rf bs5front/build/*

dev:
	pip install --upgrade pip
	pip install wheel -U
	pip install tox -U
	pip install -e .

test:
	tox

deploy:
	pip install twine
	twine upload dist/*

buildjs:
	cd bs5front/;npm install;npm run build

package:
	pip install -U hatch
	pip install -U virtualenv==20.39.1
	cd bs5front/;npm install;npm run build
	hatch build

translate:
	cd celeryanalytics;django-admin makemessages -l en
	cd bs5front/;npm run buildTranslations

buildlang:
	cd celeryanalytics;django-admin compilemessages

devjs:
	cd bs5front/;npm install;npm run dev
