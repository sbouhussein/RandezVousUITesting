"""Multiple-choice setup both platforms put on ACTIVITY_QUEST_ID's Trivia activity for one test (edited_quest(**MC_FIELDS)).
Options avoid the word "Trivia" so they can't collide with the activity card's own labels."""
TRIVIA_ID = "1003"
CORRECT = "Lighthouse"
WRONG = "Harbor"
CHOICES = [WRONG, CORRECT, "Bridge"]
PENALTY = 30
EXPLANATION = "Automated test explanation: the lighthouse was first."
# Defaults in rvsite/functions: 25 starting points, 100 per activity; one miss costs PENALTY.
EARNED_AFTER_ONE_MISS = 100 - PENALTY
SCORE_AFTER_ONE_MISS = 25 + EARNED_AFTER_ONE_MISS
# Copy shared by web and iOS: the penalty is framed as what a correct answer is worth, never as points lost.
WORTH_BEFORE_ANSWERING = f"Worth 100 pts · {PENALTY} fewer per wrong guess"
MISS_MESSAGE = "Not quite, try another."

MC_FIELDS = {
    "activityChoices": {TRIVIA_ID: CHOICES},
    "activityPromptAnswers": {TRIVIA_ID: [CORRECT]},
    "activityPenalties": {TRIVIA_ID: PENALTY},
    "activityExplanations": {TRIVIA_ID: EXPLANATION},
}

# TEAM_POINTS_QUEST_ID (seeded, no edited_quest needed): the Trivia question above plus a second one with its own penalty.
RIDDLE_ID = "1005"
RIDDLE_CORRECT = "Echo"
RIDDLE_WRONG = ["Shadow", "River", "Candle"]
RIDDLE_PENALTY = 20
# 25 starting + 100 honor + Trivia after one miss (70) = 195, just short, so ignoring the penalty (225) shows up as an early win.
# Every other activity together reaches it whatever the misses, so the Riddle can always be left for after the goal.
TEAM_POINTS_TO_WIN = 200

TEAM_POINTS_FIELDS = {
    "pointsToWin": TEAM_POINTS_TO_WIN,
    "activityChoices": {**MC_FIELDS["activityChoices"], RIDDLE_ID: [RIDDLE_WRONG[0], RIDDLE_CORRECT, *RIDDLE_WRONG[1:]]},
    "activityPromptAnswers": {**MC_FIELDS["activityPromptAnswers"], RIDDLE_ID: [RIDDLE_CORRECT]},
    "activityPenalties": {**MC_FIELDS["activityPenalties"], RIDDLE_ID: RIDDLE_PENALTY},
    "activityExplanations": {**MC_FIELDS["activityExplanations"], RIDDLE_ID: "Automated test explanation: an echo repeats you."},
}
