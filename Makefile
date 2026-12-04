# Atajos del proyecto. Escribe `make` para ver la lista. Más detalle en docs/operacion.md.
.DEFAULT_GOAL := ayuda
.PHONY: ayuda instalar test comprobar imagen publicar-test parar-test publicar estado logs probar-web imagenes reentrenar limpiar

URL ?= https://spire.alejandrogs.dev

ayuda: ## Muestra esta ayuda
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-14s %s\n", $$1, $$2}'

instalar: ## Prepara el entorno de Python para los tests (solo la primera vez o si cambian dependencias)
	python3 -m venv .venv
	.venv/bin/pip install -q -r app/requirements.txt -r requirements-dev.txt
	@echo "✔ Listo. Ahora prueba: make test"

test: ## Pasa los tests (unos segundos)
	.venv/bin/python -m pytest -q tests
	@echo "✔ Tests en verde"

comprobar: test ## Tests + JavaScript + compose + construir la imagen: lo que se mira antes de publicar
	@for f in app/web/js/*.js; do node --check $$f || exit 1; done
	docker compose -f compose.yml config -q
	docker compose -f compose.test.yml config -q
	$(MAKE) --no-print-directory imagen
	@echo "✔ Todo bien. Siguiente: make publicar-test"

imagen: ## Construye la imagen (segundos; ~13 min si toca reentrenar los modelos)
	docker compose -f compose.yml build
	@echo "✔ Imagen spire:local construida"

publicar-test: imagen ## Enciende la versión de pruebas → https://spire.test.alejandrogs.dev (solo VPN y casa)
	docker compose -f compose.test.yml up -d --wait
	@echo "✔ Pruebas en marcha. Mírala y luego apágala con: make parar-test"

parar-test: ## Apaga la versión de pruebas
	docker compose -f compose.test.yml stop
	@echo "✔ Pruebas apagadas"

publicar: imagen ## Publica en producción → https://spire.alejandrogs.dev (pide confirmación)
	@read -p "¿Publicar en producción? [s/N] " r && [ "$$r" = s ]
	docker compose -f compose.yml up -d --wait
	@echo "✔ Publicado. Compruébalo con: make probar-web"

estado: ## ¿Está encendida o dormida? (no la despierta)
	@docker ps -a --filter label=sablier.group=spire --format '  {{.Names}}: {{.Status}}'
	@docker ps -a --filter name=^test-spire$$ --format '  {{.Names}}: {{.Status}}'
	@echo "✔ «Exited» = dormida (Sablier la enciende con la primera visita), no caída"

logs: ## Últimos errores de la app (no guarda visitas, a propósito)
	docker logs --tail 50 spire
	@echo "✔ Fin del registro"

probar-web: ## Recorrido real en Firefox contra la web pública (la despierta si dormía)
	curl -sf -m 100 $(URL)/healthz && echo
	python3 -I scripts/recorrido_firefox.py $(URL) /tmp 390
	@echo "✔ Debe decir 8 predicciones, imágenes cargadas, \"csp\": [] y \"externos\": []"

imagenes: ## Baja las imágenes de cartas que falten (solo hace falta si se borra alguna; docs/imagenes.md)
	.venv/bin/python -I scripts/bajar_imagenes.py docs/imagenes.json /srv/docker/spire/imagenes
	@echo "✔ Imágenes al día"

reentrenar: ## Reconstruye sin caché y vuelve a entrenar (~13 min, ~4 GB). Después: make publicar
	docker compose -f compose.yml build --no-cache
	@echo "✔ Modelos reentrenados. Siguiente: make publicar-test"

limpiar: ## Borra cachés de Python y de pytest (nunca modelos ni imágenes)
	find app tests scripts -name __pycache__ -type d -prune -exec rm -r {} +
	rm -rf .pytest_cache
	@echo "✔ Limpio"
