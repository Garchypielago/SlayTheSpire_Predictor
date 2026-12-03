# Atajos. Más en docs/operacion.md.
CRUDOS  ?= $(HOME)/.cache/spire/crudos
MODELOS ?= /srv/docker/test/spire/modelos

.PHONY: test imagen-test entrenar-test publicar-test

test:
	.venv/bin/python -m pytest -q tests

imagen-test:
	docker compose -f compose.test.yml build

# Entrena con la misma imagen que predice (misma scikit-learn). Los archivos quedan de garchy.
# El contenedor de entrenamiento es de usar y tirar (--rm).
entrenar-test: imagen-test
	mkdir -p $(CRUDOS) $(MODELOS)
	docker run --rm --no-healthcheck --name spire-entrenar --user $$(id -u):$$(id -g) \
	  -v $(CRUDOS):/crudos -v $(MODELOS):/modelos \
	  --entrypoint python spire:test -m spire.entrenar --crudos /crudos --modelos /modelos

publicar-test: imagen-test
	docker compose -f compose.test.yml up -d --wait
