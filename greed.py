from utils.actions import Actions
from utils.hex_grid import HexUtils, HexDirection
from utils.splatbot_data_types import GameState


class Bot:
    def decide(self, game_state: GameState):
        player = game_state.me

        if player.stun > 0:
            return Actions.skip()

        hex_utils = HexUtils(game_state)
        pos = player.position
        my_pid = player.pid
        opponent = game_state.opponent

        if player.splat_cooldown == 0:
            neighbors = hex_utils.in_grid_neighbors(pos)
            non_mine = sum(1 for n in neighbors if not n.is_controlled_by(my_pid))
            if non_mine >= 4:
                # Only splat if enemy can't reach our neighbors during the 3-turn stun.
                # UNLESS opponent is stunned themselves and can't move.
                opp_dist = hex_utils.hex_distance(pos, opponent.position) if opponent else 999
                opp_stuck = opponent is None or opponent.stun > 0
                if opp_stuck or opp_dist > 4:
                    return Actions.splat()

        best_dir = self._best_direction(hex_utils, pos, player.facing, my_pid, opponent)

        if player.dash_cooldown == 0:
            neighbors = hex_utils.in_grid_neighbors(pos)
            non_mine_nearby = sum(1 for n in neighbors if not n.is_controlled_by(my_pid))
            if non_mine_nearby <= 1 and player.facing == best_dir:
                return Actions.dash(6)

        if player.facing == best_dir:
            return Actions.move()
        return Actions.face_direction(best_dir)

    def _best_direction(self, hex_utils, pos, current_facing, my_pid, opponent, lookahead=4):
        current_score = self._score_direction(hex_utils, pos, current_facing, my_pid, opponent, lookahead)
        best_dir = current_facing
        # require new direction to beat current by >4 points before turning.
        best_score = current_score + 4

        for direction in HexDirection:
            if direction == current_facing:
                continue
            score = self._score_direction(hex_utils, pos, direction, my_pid, opponent, lookahead)
            if score > best_score:
                best_score = score
                best_dir = direction

        return best_dir

    def _score_direction(self, hex_utils, pos, direction, my_pid, opponent, lookahead=4):
        score = 0
        cur_pos = pos

        for step in range(1, lookahead + 1):
            next_pos = hex_utils.hex_neighbor(cur_pos, direction)
            tile = hex_utils.hex_at(next_pos)

            if tile is None:
                if step == 1:
                    score -= 100
                break

            weight = lookahead - step + 1

            if tile.controller is None:
                score += weight
            elif not tile.is_controlled_by(my_pid):
                score += weight * 2

            # Intercept bonus: prioritize tiles we arrive at before the opponent does
            if opponent is not None and opponent.stun == 0:
                opp_dist = hex_utils.hex_distance(opponent.position, next_pos)
                if step < opp_dist:
                    score += weight * 2  # we win the race — strong bonus
                elif step == opp_dist:
                    score += weight * 0.5  # tied arrival — small bonus

            cur_pos = next_pos

        return score
