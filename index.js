window.addEventListener('DOMContentLoaded', () => {
  document.body.classList.add('loaded');
  const modal = document.getElementById('modal');
  const closeBtn = document.getElementById('modal-close');
  // Show modal after 3s only on homepage
  if (modal) {
    setTimeout(() => {
      modal.classList.remove('hidden');
    }, 3000);
    closeBtn.onclick = () => {
      modal.classList.add('hidden');
    };
    window.onclick = (event) => {
      if(event.target === modal) {
        modal.classList.add('hidden');
      }
    };
  }
});