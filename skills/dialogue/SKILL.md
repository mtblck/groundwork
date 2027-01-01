---
name: dialogue
description: Write, rewrite or review what characters say in a game, so each sounds like themselves and reacts to what has happened. Use before writing a scene, quest text or barks, when dialogue feels off, flat, preachy or samey, when adding a new character or porting a script, or before calling a chapter's words finished.
---

# Dialogue

The usual fault in dialogue written by Claude is not bad lines. Each line is fine, and every person says them the same way: a short flat sentence, then a dry twist, then the moral. Read one alone and it charms. Read thirty and everybody is the same clever narrator. Most of what follows is there to catch that.

## Before writing

1. **Find what exists.** Earlier scripts, character notes, a version of the game in another engine. A port once cut eight villagers to a line or two each, and lost voices that were already good.
2. **Write a voice for each person, and get it approved before any scene.** Half a page at most, in the game's own documents:
   - **How they talk:** sentence length, whether they finish sentences, what they leave out, whether they use contractions, what every subject comes back to.
   - **When they're worried or cornered:** this should change the way they talk, not only the words.
   - **What they keep back,** and what makes them say it.
   - **Never:** one thing this person wouldn't say. It's the quickest way to tell two people apart.
   - **Three sample lines,** on ordinary subjects. If a line would suit anyone else, replace it.
3. **Set them side by side** in one table. Two people with the same length, the same humor and the same manners are one person. Change one of them.
4. **Give out the jokes.** Decide who is funny and how. If everyone is dry, nobody is.

## For each scene, answer first

- What does this person want from the player right now? "To be left alone" counts. "To explain the quest" doesn't.
- What are they not saying?
- What has changed since the last time they spoke, and how do they know about it?
- What must the player know by the end? Put it in one line, early or last, in plain words. Instructions are never the place for style.

## While writing

- **Nobody says the theme.** If the game is about looking twice, no one tells you to look twice. Let one person say it once, when it costs them something.
- **Let them be wrong,** change the subject, or answer a different question.
- **Cut the last sentence** and see if the line is better. It was often the twist.
- **Avoid the patterns that give it away:** "That isn't X, it's Y", neat sayings, three things in a row, a question answered with a riddle.
- **Speech, not narration,** if the screen shows a face. Keep one style across the whole game.
- **The player's choices lead to different places.** Three ways of asking the same thing is one choice. Keep them short, and don't repeat the chosen one back.
- **A long talker gets two lines,** not one line that overflows the box.

## Check

1. Put the lines in a table, `moment<TAB>speaker<TAB>line`, with the moments in story order, and run:

   ```
   python scripts/lines.py lines.tsv --watch look,careful,true
   ```

   It measures each speaker, names pairs who sound alike, and lists lines too long for the box (`--box`, 120 characters by default), leftover narration in quotation marks, people who have new words in only one moment, and lines with words you're watching. It finds places to look. It can't tell good from bad, so never rewrite a line to please it.
2. **Cover the names.** `--quiz 24` prints lines without their speakers. Write down who says each one, then run it again with `--key`. It's a weak test from whoever wrote the lines, so say so, and give it to someone else when it matters. Every wrong guess is a voice to sharpen.
3. **Who knows what.** Where paths rejoin, read each line as if the player came the other way. Nobody may mention something they haven't seen or heard, and nobody may miss something they must have.
4. **Dropped threads.** List each thing a person promises, mentions or asks about, and where it comes back.
5. **Read the whole thing in order, in one go.** Sameness only shows at length.

## Report

Show old and new lines side by side and let the owner of the game judge the voices. Say what was measured, what you only judged by reading, and which facts you made up. Invented facts go in the game's documents, or out of the line.
