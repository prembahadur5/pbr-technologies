document.addEventListener('click', function (event) {
  const link = event.target.closest('.main-nav a');
  if (link) document.body.classList.remove('menu-open');
});
