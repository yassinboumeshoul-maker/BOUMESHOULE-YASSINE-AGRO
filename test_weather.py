import requests

res = requests.post('http://localhost:5000/weather', json={'ville': 'Casablanca'})
print("Status:", res.status_code)
print("Response:", res.text)
