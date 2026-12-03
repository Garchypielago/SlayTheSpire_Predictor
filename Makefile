# Atajos. Más en docs/operacion.md.
.PHONY: test imagen publicar-test parar-test publicar reentrenar

test:
	.venv/bin/python -m pytest -q tests

# Construye la imagen (entrena los modelos dentro si cambió algo de lo que los produce: ~13 min; si no, segundos).
imagen:
	docker compose -f compose.yml build

publicar-test: imagen
	docker compose -f compose.test.yml up -d --wait

parar-test:
	docker compose -f compose.test.yml stop

# Producción. Sablier la apaga sola tras 30 min sin visitas y la enciende con la siguiente.
publicar: imagen
	docker compose -f compose.yml up -d --wait

# Reentrenar a la fuerza (mismos datos y ajustes: solo hace falta si cambian scikit-learn o numpy, y eso ya rehace
# la capa solo). Después: make publicar.
reentrenar:
	docker compose -f compose.yml build --no-cache
