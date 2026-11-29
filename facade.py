import requests
from sseclient import SSEClient

from core import create_game


class GameWrapper:

    def __init__(self, api_host: str, player_name: str):
        print("Creating game. This may take a while...")

        # an empty table with classic rules, then we take a seat and the resident AI the other one
        session = self.request('POST', f'{api_host}/sessions', json={
            "name": f"{player_name}'s Session",
            "columns": 8,
            "rows": 8,
            "mods": []
        })
        session_id = session['id']
        joined = self.request('POST', f'{api_host}/sessions/{session_id}/players', json={"name": player_name})
        self.request('POST', f'{api_host}/sessions/{session_id}/ai', json={"level": "medium"})
        session = self.request('GET', f'{api_host}/sessions/{session_id}')

        my_game = create_game(session, joined['player']['id'])
        print('Done')

        self.game = my_game
        self.api_host = api_host
        self.session_id = session_id
        self.player_id = joined['player']['id']
        self.token = joined['token']

    @staticmethod
    def request(method: str, url: str, **kwargs):
        response = requests.request(method, url, timeout=90, **kwargs)
        response.raise_for_status()
        return response.json() if response.content else None

    def is_my_turn(self, session: dict) -> bool:
        return session['status'] == 'playing' and session['current_player_id'] == self.player_id

    def update_board(self, session: dict):
        # API board: top row first, 0 is empty, otherwise the color of the disc
        self.game.board.data = [
            [self.game.board.emptyFiller if cell == 0 else str(cell) for cell in row]
            for row in session['board']
        ]

    def winner_name(self, session: dict) -> str:
        if session['status'] == 'draw':
            return 'Nobody, it is a draw'
        for player in session['players']:
            if player['id'] == session['winner_id']:
                return player['name']
        return '?'

    def send_move_response(self, response: int):

        print("Selected move", response)

        url = f'{self.api_host}/sessions/{self.session_id}/moves'
        self.request('POST', url, json={'column': int(response)}, headers={'X-Player-Token': self.token})

    def start(self) -> SSEClient:
        # every event carries the whole session; the first one is a snapshot
        client = SSEClient(f'{self.api_host}/sessions/{self.session_id}/events')
        client.chunk_size = 512
        return client

    def end(self):

        requests.delete(f'{self.api_host}/sessions/{self.session_id}')

    def display_board(self):
        for x in self.game.board.data:
            for y in x:
                print(y, end='')
            print()
        print()
        for x in range(len(self.game.board.data[0])):
            print(x, end='')
        print()
