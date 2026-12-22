# Page 10: Deliver the coffee

**Starts with:** `front-cam`, `station-tag` and `tray-cam` ready, and the learner's `go_to()` and `dock()` working (pages 5 and 9).

Four steps. Values are in `config.md`. The learner's mission takes an order, delivers it, brings the robot home, and stops when a stage fails. One order takes about 2 to 3 minutes.

## Step 1: Undock

- **Teach:** docked, the robot is 0.1 m from the cabinet, where `nav` can't plan. The mission undocks first: MoveStraight -700 mm at 150 mm/s.
- **User:** if the robot is still docked from page 9, on this machine's **CONTROL** tab, on the `tracer` card, **MoveStraight** -700 mm. Otherwise, nothing to do.
- **Ask** with `ask_user_question`: "Is the robot still docked at the coffee station? If it is, drive it -700 mm from the tracer card on this machine's CONTROL tab." Options exactly: **I backed it out**, **It isn't docked**.

## Step 2: Write mission()

- **Teach:** the robot is a set of services, each answering one question: SLAM "where am I", navigation "how do I get there", the tag tracker "where is the station", the station "give me a cup". A mission calls them in order, and checks each stage before the next: a later stage can't fix an earlier one that failed.
- **User:** in the course's editor, open `mission.py` and write `mission()`: the stages in order, from `mission_stages.py`: place the order, `go_to` the station, dock, load, undock (-700 mm at 150 mm/s), `go_to` the order's desk, hand off, and return to the charging dock. After each, stop the mission if it failed.
- **Ask** with `confirm_and_continue`, message: "Switch to the course page and write mission() in mission.py, in its editor. Then come back here." Action: "I wrote mission()".

## Step 3: One order

- **User:** keep nav-stack-ui closed. Watch in the `overview-cam` and `tray-cam` cards. In the course's terminal:

```sh
python mission.py
course-tools check-exercise 7
```

  `course-tools handoff`, which the mission runs at the desk, stands in for the person who takes the cup.
- **Ask** with `ask_user_question`, question: "Switch to the course page and run python mission.py, then course-tools check-exercise 7, in its terminal. Then come back here." One field: "Paste what the mission and the check printed".
- **Check:** every stage printed ok, and `7.1` and `7.2` PASS: the cup on the order's desk, the robot within 0.25 m of the charging dock. The way to desk-2 goes round the zones and takes about 107 s.
- **Fix:** `troubleshooting.md`, "The mission".

## Step 4: A failed order

- **User:** in the course's terminal:

```sh
python mission.py --fail
course-tools check-exercise 7
```

  It orders to desk-6, which isn't on the map, so the drive to the desk fails.
- **Ask** with `ask_user_question`, question: "Switch to the course page and run python mission.py --fail, then course-tools check-exercise 7, in its terminal. Then come back here." One field: "Paste what the mission and the check printed".
- **Check:** the mission stopped at the drive to the desk, with the stages before it ok, and the check PASSes. If it carried on past the failure, `mission()` doesn't stop on a failed stage.
- Afterwards the robot is where the mission stopped, with the cup on its tray. Driving home: `python go_to.py charging-dock`.

Then follow "End the page" in the skill.
