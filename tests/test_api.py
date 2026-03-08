import pytest
import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.app import app


@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


class TestAPI:
    def test_health_check(self, client):
        response = client.get('/api/health')
        assert response.status_code == 200
        data = response.get_json()
        assert data['status'] == 'healthy'

    def test_search_papers(self, client):
        response = client.get('/api/papers/search?query=machine%20learning&max_results=5')
        assert response.status_code == 200
        data = response.get_json()
        assert 'papers' in data

    def test_list_papers(self, client):
        response = client.get('/api/management/papers')
        assert response.status_code == 200
        data = response.get_json()
        assert 'papers' in data

    def test_detect_language(self, client):
        response = client.post('/api/translation/detect',
                              json={'text': 'Hello, world!'})
        assert response.status_code == 200
        data = response.get_json()
        assert 'language' in data


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
