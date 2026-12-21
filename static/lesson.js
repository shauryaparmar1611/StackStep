const scrollKey = 'stackstep.answerScrollY';

document.querySelectorAll('form').forEach(form => {
  form.addEventListener('submit', event => {
    if (form.dataset.busy) {
      event.preventDefault();
      return;
    }
    form.dataset.busy = 'true';
    if (form.id === 'answer') {
      try {
        sessionStorage.setItem(scrollKey, String(window.scrollY));
      } catch {
        // Storage is optional for submitting an answer or requesting a hint.
      }
    }
  });
});

window.addEventListener('pageshow', () => {
  document.querySelectorAll('form').forEach(form => delete form.dataset.busy);

  let savedScroll;
  try {
    savedScroll = sessionStorage.getItem(scrollKey);
    sessionStorage.removeItem(scrollKey);
  } catch {
    return;
  }
  if (savedScroll === null) return;

  const prediction = document.querySelector('#prediction');
  if (prediction) {
    prediction.focus({preventScroll: true});
    if (prediction.value) prediction.select();
  }
  window.scrollTo(0, Number(savedScroll));
});
