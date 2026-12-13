from fastapi.testclient import TestClient
from app.main import app
client=TestClient(app)
def test_scenarios():
 assert len(client.get('/api/scenarios').json())==5
def test_intake():
 r=client.post('/api/intake',json={'message':'The dashboard is showing incorrect numbers.'})
 assert r.status_code==200
 assert r.json()['request_id']
 assert r.json()['category'] in ['bug','feature','enhancement','configuration/operations','duplicate']
