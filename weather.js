const apiKey = '7ee12bf77c90d5ad91e695fbb047681a'; // Replace with your actual OpenWeatherMap API key

// Auto-detect location button click handler with async
document.getElementById('btnAutoLocate').addEventListener('click', async () => {
  const locationInput = document.getElementById('location');
  if ('geolocation' in navigator) {
    locationInput.value = 'Detecting location...';
    navigator.geolocation.getCurrentPosition(async (position) => {
      const lat = position.coords.latitude;
      const lon = position.coords.longitude;

      try {
        const resp = await fetch(`https://api.openweathermap.org/geo/1.0/reverse?lat=${lat}&lon=${lon}&limit=1&appid=${apiKey}`);
        const data = await resp.json();
        console.log(data); // DEBUG

        if (data && data.length > 0 && data[0].name) {
          locationInput.value = data[0].name;
        } else {
          alert('Could not detect city name. Please enter manually.');
          locationInput.value = '';
        }
      } catch (error) {
        alert('Error fetching location data. Please enter manually.');
        locationInput.value = '';
      }
    }, () => {
      alert('Location permission denied. Please enter manually.');
      locationInput.value = '';
    });
  } else {
    alert('Geolocation is not supported by your browser.');
  }
});

// Weather advisory form submit handler with async
document.getElementById('weatherForm').addEventListener('submit', async (event) => {
  event.preventDefault();

  const location = document.getElementById('location').value.trim();
  const crop = document.getElementById('crop').value;
  const resultsDiv = document.getElementById('results');

  if (!location || !crop) {
    resultsDiv.innerHTML = '<p>Please enter a valid location and select a crop.</p>';
    return;
  }

  resultsDiv.innerHTML = '<p>Loading weather and advisory data...</p>';

  try {
    const response = await fetch('http://127.0.0.1:5000/weather', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ location, crop })
});

    if (response.ok) {
      const data = await response.json();

      if (data.error) {
        resultsDiv.innerHTML = `<p style="color:red;">${data.error}</p>`;
        return;
      }

      resultsDiv.innerHTML = `
        <div class="weather-info">
          <h3>Weather for ${data.location}</h3>
          <p><b>Temperature:</b> ${data.temperature} °C</p>
          <p><b>Humidity:</b> ${data.humidity} %</p>
          <p><b>Condition:</b> ${data.weather}</p>
          <p><b>Wind Speed:</b> ${data.wind} m/s</p>
          <p><b>Rainfall (last 3h):</b> ${data.rainfall} mm</p>
        </div>
        <div class="advisory">
          <h4>Crop Advisory</h4>
          <ul>
            ${data.advisory.map(item => `<li class="${item.type}">${item.msg}</li>`).join('')}
          </ul>
        </div>
      `;
    } else {
      resultsDiv.innerHTML = '<p style="color:red;">Failed to load weather data. Please try again.</p>';
    }
  } catch (error) {
    resultsDiv.innerHTML = `<p style="color:red;">Error: ${error.message}</p>`;
  }
});
// 1. Create and style the suggestion box
const locationInput = document.getElementById('location');

// Ensure the location input parent is positioned relative
locationInput.parentNode.style.position = 'relative';

const suggestionBox = document.createElement('div');
suggestionBox.style.position = 'absolute';
suggestionBox.style.background = '#fff';
suggestionBox.style.border = '1px solid #bbb';
suggestionBox.style.borderTop = 'none';
suggestionBox.style.borderRadius = '0 0 8px 8px';
suggestionBox.style.boxShadow = '0 8px 24px rgba(0,0,0,0.07)';
suggestionBox.style.zIndex = '99';
suggestionBox.style.maxHeight = '180px';
suggestionBox.style.overflowY = 'auto';
suggestionBox.style.width = locationInput.offsetWidth + 'px';
suggestionBox.style.display = 'none';

locationInput.parentNode.appendChild(suggestionBox);

// 2. Position box directly below input
function positionSuggestionBox() {
  suggestionBox.style.left = locationInput.offsetLeft + 'px';
  suggestionBox.style.top = (locationInput.offsetTop + locationInput.offsetHeight) + 'px';
  suggestionBox.style.width = locationInput.offsetWidth + 'px';
}

// 3. Debounce input handler to fetch suggestions
let debounceTimer;
locationInput.addEventListener('input', () => {
  positionSuggestionBox();
  clearTimeout(debounceTimer);
  const query = locationInput.value.trim();
  if (query.length < 3) {
    suggestionBox.innerHTML = '';
    suggestionBox.style.display = 'none';
    return;
  }
  debounceTimer = setTimeout(async () => {
    try {
      const resp = await fetch(
        `https://api.openweathermap.org/geo/1.0/direct?q=${encodeURIComponent(query)}&limit=5&appid=${apiKey}`
      );
      const suggestions = await resp.json();
      suggestionBox.innerHTML = '';
      if (!Array.isArray(suggestions) || suggestions.length === 0) {
        suggestionBox.style.display = 'none';
        return;
      }
      suggestions.forEach(item => {
        const div = document.createElement('div');
        div.textContent = `${item.name}${item.state ? ', ' + item.state : ''}${item.country ? ', ' + item.country : ''}`;
        div.style.padding = '10px 14px';
        div.style.cursor = 'pointer';
        div.style.borderBottom = '1px solid #eee';
        div.addEventListener('mouseover', () => div.style.background = '#f2f2f2');
        div.addEventListener('mouseout', () => div.style.background = '#fff');
        div.onclick = () => {
          locationInput.value = `${item.name}${item.state ? ', ' + item.state : ''}${item.country ? ', ' + item.country : ''}`;  // Autocomplete on click
          suggestionBox.style.display = 'none';
        };
        suggestionBox.appendChild(div);
      });
      suggestionBox.style.display = 'block';
      positionSuggestionBox();
    } catch (e) {
      suggestionBox.innerHTML = '';
      suggestionBox.style.display = 'none';
    }
  }, 300);
});

// 4. Reposition box on focus/resize for consistent appearance
locationInput.addEventListener('focus', positionSuggestionBox);
window.addEventListener('resize', positionSuggestionBox);

// 5. Hide suggestions dropdown when clicking outside
document.addEventListener('click', e => {
  if (e.target !== locationInput && !suggestionBox.contains(e.target)) {
    suggestionBox.style.display = 'none';
  }
});