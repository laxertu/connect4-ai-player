import json
import logging
from json import JSONDecodeError

from cleo.commands.command import Command
from cleo.application import Application
from cleo.helpers import argument, option

from scoring_function import scoring_function
from facade import GameWrapper

def main(api_host: str, player_name: str):
    game_wrapper = GameWrapper(api_host, player_name)
    game_wrapper.game.custom_scoring_function = scoring_function
    my_game = game_wrapper.game

    print(f'Visit {api_host}/#/session/{game_wrapper.session_id}')
    input('Press [ENTER] when ready')

    # Rock and roll!
    c = game_wrapper.start()
    answered = None

    try:

        for m in c:
            if m.event not in ('snapshot', 'player_joined', 'move', 'game_over'):
                continue
            try:
                session = json.loads(m.data)
            except JSONDecodeError:
                logging.warning(f'wrong json: {m.data}')
                continue

            if session['status'] in ('won', 'draw'):
                game_wrapper.update_board(session)
                game_wrapper.display_board()
                print()
                print('*** AND THE WINNER IS ***')
                print(game_wrapper.winner_name(session))
                print()
                input('Press [ENTER] to close the game')
                game_wrapper.end()
                exit(0)

            # several events can show the same turn: answer each one once
            if game_wrapper.is_my_turn(session) and session['board'] != answered:
                print()
                print("Move requested")
                answered = session['board']
                my_game.current_player = 1
                game_wrapper.update_board(session)
                game_wrapper.display_board()
                game_wrapper.send_move_response(my_game.player.ask_move(my_game))

    except KeyboardInterrupt:
        print('Closing...')
        game_wrapper.end()
        print('Done')


class Main(Command):
    default_player_name = "Unnamed Player"
    name = "start"
    description = "Start a game"

    options = [
        option(
            "host",
            description="Host to connect to",
            default="https://connect4-api.onrender.com",
            flag=False,
        )
    ]

    def handle(self):
        #host = self.ask(f'Connect to [Default: {Main.default_host}]', default=self.default_host)
        host = self.option("host")
        player_name = self.ask(f'Player name [Default: {Main.default_player_name}]', default=self.default_player_name)
        self.line(f'Connecting to {host}')
        main(host, player_name)




app = Application()
app.add(Main())

if __name__ == '__main__':
    app.run()