// Portada: cada botón de personaje lleva a su tablero (antes, onclick="Redirect(...)" en el HTML).
document.querySelectorAll('[data-char]').forEach(button => {
    button.addEventListener('click', () => {
        window.location.href = 'main.html?char=' + encodeURIComponent(button.dataset.char);
    });
});
