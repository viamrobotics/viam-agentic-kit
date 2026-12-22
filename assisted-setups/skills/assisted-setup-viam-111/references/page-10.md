# Page 10: Deliver the coffee

**Starts with:** `front-cam`, `tray-cam` and `station-tag` ready, `course-tools check-exercise localize` passing, and the learner's `go_to()` and `dock()` working (pages 5 and 9).

Four steps. Values are in `config.md`. You take the learner through each step. The learner writes `mission()`, which runs a whole delivery and stops when a stage fails, and runs it.

## Step 1: Back out of the station

- **Teach:** docked, the robot is so close to the cabinet that `nav` can't plan a path from there. The mission has to back the robot out the same way after it loads each cup.
- **User:** if the robot is still docked from page 9, on this machine's **CONTROL** tab, on the `tracer` card, **MoveStraight** with -700 mm. Otherwise, nothing to do.
- **Ask** with `ask_user_question`: "Is the robot still docked at the coffee station? If it is, drive it -700 mm from the tracer card on this machine's CONTROL tab." Options exactly: **I backed it out**, **It isn't docked**.

## Step 2: Write mission()

- **Teach:** each resource answers one question: `slam`, where am I; `nav`, how do I get there; `station-tag`, where exactly is the station; `coffee-station`, can I have a cup. A mission calls them in order, and checks each stage before the next, because a later stage can't fix an earlier one that failed.
- **User:** in the course's editor, open `mission.py` and complete `mission()`. The eight stages are written in `mission_stages.py`, and listed out of order in the function's docstring. They use the learner's own `go_to()` and `dock()`. `stage()` prints a stage's name, runs it, and returns something true if it worked. In place of the line `raise NotImplementedError(...)`, they:
  1. Put the eight stages in order. Before each one, ask what has to be true for it to work.
  2. Check each stage's result, and return `False` if it failed, so nothing after it runs:

```python
if not await stage("undock", undock(robot)):
    return False
```

     For the `order` stage, keep the result in a variable before checking it: a later stage needs `order["location"]`.
  3. Return `True` if every stage worked.
- The order of the stages and the code are theirs (rule 9): don't give the order. If they're stuck, `solutions/mission.py`, which the course page opens, has one way.
- **Ask** with `confirm_and_continue`, message: "Switch to the course page, write mission() in mission.py in its editor, and save the file. Then come back here." Action: "I wrote mission() and saved mission.py".

## Step 3: Deliver one order

- **User:** keep nav-stack-ui closed. Watch in the `overview-cam` and `tray-cam` cards. In the course's terminal:

```sh
cd ~/exercises/course-files
python mission.py
course-tools check-exercise deliver
```

  One order takes about 2 to 4 minutes, depending on the desk. At the desk, the mission runs `course-tools handoff`, which stands in for the person who takes the cup.
- **Ask** with `ask_user_question`, question: "Switch to the course page and run python mission.py, then course-tools check-exercise deliver, in its terminal. Then come back here." One field: "Paste what the mission and the check printed".
- **Check:** the mission ends with `return: ok` and `mission complete`, and the check's `deliver` and `return` lines PASS: the cup is on the order's desk, and the robot is at the charging dock.
- **Fix:** `NotImplementedError: write mission`: step 2 isn't done, or the file isn't saved; nothing has run. Anything else: `troubleshooting.md`, "The mission".

## Step 4: Make it fail

- **Teach:** a mission that works when everything goes right is half the job. This order is to desk-6, which isn't on the map.
- **User:** in the course's terminal:

```sh
cd ~/exercises/course-files
python mission.py --fail
course-tools check-exercise deliver
```

- **Ask** with `ask_user_question`, question: "Switch to the course page and run python mission.py --fail, then course-tools check-exercise deliver, in its terminal. Then come back here." One field: "Paste what the mission and the check printed".
- **Check:** the robot fetches the cup, then stops beside the station. The mission ends with `to the desk: FAILED` and `mission stopped`, and both of the check's lines PASS: it stopped at the drive to the desk, and the cup was loaded before that. `FAILED` is the right answer here; say so.
- **Fix:** the mission carried on past the failure: a stage's result isn't checked. Every stage needs its own `if not ...: return False`.
- This is the last exercise: say that the robot can stay where it stopped, with the cup on its tray.

Then follow "End the page" in the skill.
