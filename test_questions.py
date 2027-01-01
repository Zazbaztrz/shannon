"""Checks "ask him if he's coming" against what you'd really send. Run: python3 test_questions.py"""

import sys

import questions

checked = wrong = 0
for said, wanted in {
    "if he's coming tonight": "Are you coming tonight?", "him if he's coming tonight": "Are you coming tonight?", "if she wants pizza": "Do you want pizza?", "if they want to play golf Saturday": "Do you want to play golf Saturday?", "if he got my email": "Did you get my email?", "if she saw the game": "Did you see the game?",
    "if he finished the homework": "Did you finish the homework?", "if he called his mom": "Did you call your mom?", "if he stopped by the store": "Did you stop by the store?", "if he tried it": "Did you try it?", "if she can pick me up": "Can you pick me up?", "if he could send me the notes": "Could you send me the notes?", "if he'll be there": "Will you be there?",
    "if he has my charger": "Do you have my charger?", "if he's seen the new Dune": "Have you seen the new Dune?", "whether he's going or not": "Are you going?", "if she's mad at me": "Are you mad at me?", "if we're still on for tonight": "Are we still on for tonight?", "if I can borrow his clubs": "Can I borrow your clubs?", "if it's okay": "Is it okay?", "if there's class tomorrow": "Is there class tomorrow?",
    "if the meeting is still on": "Is the meeting still on?", "if he needs anything from the store": "Do you need anything from the store?", "if he still wants to go": "Do you still want to go?", "if he likes the new driver": "Do you like the new driver?", "if they watched the Panthers": "Did you watch the Panthers?", "if he texted her": "Did you text her?", "if she told him": "Did you tell him?",
    "what time class is": "What time is class?", "what time is class": "What time is class?", "when he gets home": "When do you get home?", "where he is": "Where are you?", "how she's doing": "How are you doing?", "how the interview went": "How did the interview go?", "how it went": "How did it go?", "what he wants for dinner": "What do you want for dinner?", "what he's doing": "What are you doing?",
    "when practice starts": "When does practice start?", "where the party is": "Where is the party?", "what the plan is": "What is the plan?", "who won": "Who won?", "what happened": "What happened?", "who's going": "Who's going?", "how much it costs": "How much does it cost?", "how much they charge": "How much do you charge?", "what time he's leaving": "What time are you leaving?", "how far away he is": "How far away are you?",
    "why he left": "Why did you leave?", "what he thinks about IonQ": "What do you think about IonQ?", "how his day was": "How was your day?", "when his flight lands": "When does your flight land?", "where we're eating": "Where are we eating?", "what time we're meeting": "What time are we meeting?", "when I should be there": "When should I be there?",
    "him to call me": "Can you call me?", "her to send me the address": "Can you send me the address?", "them to bring their clubs": "Can you bring your clubs?", "him about the audit": None, "about the audit": None, "for the notes": None, "him": None, "": None,
}.items():
    got = questions.to_them(said)
    checked += 1
    if got != wanted:
        wrong += 1
        print(f"WRONG  ask {said}\n       {got}\n       wanted {wanted}")
for words, wanted in {
    "happy new year and tell her to call me": "happy new year. Can you call me?", "I'm on my way and tell him to save me a seat": "I'm on my way. Can you save me a seat?", "goodnight and tell her I love her": "goodnight. I love you", "see you soon and let her know I'm bringing dessert": "see you soon. I'm bringing dessert",
    "happy birthday and tell him he's the best": "happy birthday. You're the best", "I finished the deck and ask when she wants to meet": "I finished the deck. When do you want to meet?", "I'm running ten minutes late": "I'm running ten minutes late", "bring chips and ask away": "bring chips and ask away",
}.items():
    got = questions.and_then(words)
    checked += 1
    if got != wanted:
        wrong += 1
        print(f"WRONG  {words}\n       {got}\n       wanted {wanted}")
print(f"{checked} questions checked, {wrong} wrong")
sys.exit(bool(wrong))
