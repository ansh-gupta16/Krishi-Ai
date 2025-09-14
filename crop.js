window.addEventListener('DOMContentLoaded', () => {
  document.body.classList.add('loaded');
  const form = document.getElementById('cropForm');
  const resultBox = document.getElementById('result');

  form.addEventListener('submit', async (e) => {
    e.preventDefault();

    const data = {
      N: Number(form.N.value),
      P: Number(form.P.value),
      K: Number(form.K.value),
      temperature: Number(form.temperature.value),
      rainfall: Number(form.rainfall.value),
      humidity: Number(form.humidity.value),
      soil_type: form.soil_type.value,
      ph: Number(form.ph.value),
    };

    resultBox.textContent = '';
    resultBox.classList.add('hidden');

    try {
      const response = await fetch('http://localhost:5000/predict', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          N: data.N,
          P: data.P,
          K: data.K,
          temperature: data.temperature,
          rainfall: data.rainfall,
          humidity: data.humidity,
          "Soil Type": data.soil_type,
          ph: data.ph
        }),
      });

      if (!response.ok) {
        const errorData = await response.json();
        resultBox.textContent = '⚠ Error: ' + errorData.error;
        resultBox.classList.remove('hidden');
        resultBox.style.background = '#ffe5e5';
        resultBox.style.borderColor = '#e05252';
        return;
      }

      const { recommended_crop } = await response.json();

      resultBox.style.background = '#d7f1d7';
      resultBox.style.borderColor = '#62a552';
      resultBox.textContent = `✅ Recommended Crop: ${recommended_crop}`;
      resultBox.classList.remove('hidden');
      resultBox.animate(
        [
          { opacity: '0', transform: 'scale(0.8)' },
          { opacity: '1', transform: 'scale(1)' },
        ],
        {
          duration: 400,
          easing: 'ease-out',
        }
      );
    } catch (error) {
      resultBox.textContent = '⚠ Failed to connect to backend API.';
      resultBox.classList.remove('hidden');
      resultBox.style.background = '#ffe5e5';
      resultBox.style.borderColor = '#e05252';
    }
  });
});