# Discovery pilot evidence

**Pilot** 50 saved in 9350 active seconds (19.3/hour, median attempt 174 s), 0 failed attempts, 4 repairs, 0 completed call retries.

**Repeat** 11 saved in 1942 active seconds (20.4/hour, median attempt 195 s), 0 failed attempts, 0 repairs, 0 completed call retries.

## Selection limits

Four turns in 49/50 stories. Four payoffs in 48/50. Twist recorded in 25/50.

## Sensitivity to exact paragraph matching

Cells show mean agreement and eligible story count. Two empty lists agree. Conditional timing rows retain the usual ten percentage point tolerance.

| Measure | Pilot / Repeat | Pilot / Claude | Pilot / OpenAI | Claude / OpenAI |
| --- | --- | --- | --- | --- |
| Identical definition | 100% (11) | 0% (11) | 0% (11) | 0% (11) |
| Same scene count | 100% (11) | 27% (11) | 36% (11) | 27% (11) |
| Exact breaks | 100% (11) | 79% (11) | 83% (11) | 83% (11) |
| Exact reveals | 100% (11) | 60% (11) | 57% (11) | 74% (11) |
| Exact climax | 100% (11) | 45% (11) | 45% (11) | 73% (11) |
| Exact main turn | 100% (11) | 55% (11) | 64% (11) | 64% (11) |
| Exact question onset | 100% (11) | 45% (11) | 45% (11) | 64% (11) |
| Twist presence | 100% (11) | 82% (11) | 91% (11) | 91% (11) |
| Twist timing when both present | 100% (5) | 67% (3) | 50% (4) | 100% (3) |
| Answer timing when both answered | 100% (11) | 82% (11) | 82% (11) | 82% (11) |

## Pilot consistency flags

- tell-tale-heart — plant after halfway in paragraph(s) 11
- open-window — twist paragraph starts before the last fifth
- interlopers — plant after halfway in paragraph(s) 16, 12
- the-sisters — open question, omit answer timing
- the-boarding-house — open question, omit answer timing
- the-boarding-house — unclear outcome
- la-belle-zoraide — plant after halfway in paragraph(s) 25, 27
- life-of-ma-parker — plant after halfway in paragraph(s) 43
- her-first-ball — plant after halfway in paragraph(s) 24
- the-well — plant after halfway in paragraph(s) 109, 115, 104
- lost-face — plant after halfway in paragraph(s) 37
- the-schartz-metterklume-method — plant after halfway in paragraph(s) 29
- mother — plant after halfway in paragraph(s) 14
- a-scandal-in-bohemia — plant after halfway in paragraph(s) 171

## Sensitivity to sample composition

### Pilot and Claude

Shortest five versus longest six by cleaned word count. Range after dropping each of 7 authors in turn. These are descriptive checks.

| Field | Short | Long | Omit one author |
| --- | --- | --- | --- |
| scene breaks | 89% | 82% | 84% to 88% |
| scene roles (six) | 68% | 77% | 68% to 75% |
| key reveals | 91% | 88% | 89% to 91% |
| details | 60% | 58% | 55% to 64% |
| main turn | 80% | 83% | 78% to 90% |
| climax | 80% | 67% | 67% to 78% |
| ending: outcome | 100% | 83% | 89% to 100% |

Timing check against 102 ordered pairs of different stories by different authors. The same timing rules can match unrelated events. These pairs reuse stories and are descriptive only.

| Field | Same story | Different stories |
| --- | --- | --- |
| scene breaks | 85% | 35% |
| key reveals | 90% | 64% |
| details | 59% | 27% |
| main turn | 82% | 28% |
| climax | 73% | 32% |
| all turns | 80% | 63% |

### Pilot and OpenAI

Shortest five versus longest six by cleaned word count. Range after dropping each of 7 authors in turn. These are descriptive checks.

| Field | Short | Long | Omit one author |
| --- | --- | --- | --- |
| scene breaks | 94% | 82% | 84% to 89% |
| scene roles (six) | 60% | 67% | 57% to 70% |
| key reveals | 78% | 89% | 83% to 87% |
| details | 60% | 59% | 52% to 66% |
| main turn | 60% | 83% | 67% to 78% |
| climax | 80% | 67% | 67% to 78% |
| ending: outcome | 100% | 83% | 89% to 100% |

Timing check against 102 ordered pairs of different stories by different authors. The same timing rules can match unrelated events. These pairs reuse stories and are descriptive only.

| Field | Same story | Different stories |
| --- | --- | --- |
| scene breaks | 87% | 38% |
| key reveals | 84% | 54% |
| details | 59% | 25% |
| main turn | 73% | 24% |
| climax | 73% | 36% |
| all turns | 78% | 59% |

## Standard agreement

Each cell is the average agreement over the stories both sets encoded, from 0% to 100%. Positions match within 100 thousandths and scene breaks within 50. Reveals and details are matched both ways. SBF1's scene roles are folded into the draft's six, and its reveals are its major ones.

| Field | Pilot / Repeat (11) | Pilot / Claude (11) | Pilot / OpenAI (11) | Claude / OpenAI (11) |
| --- | --- | --- | --- | --- |
| scene breaks | 100% | 85% | 87% | 86% |
| scene roles (six) | 100% | 73% | 64% | 71% |
| climax | 100% | 73% | 73% | 91% |
| main turn | 100% | 82% | 73% | 73% |
| ending code | 100% | 64% | 91% | 73% |
| key reveals | 100% | 90% | 84% | 83% |
| details | 100% | 59% | 59% | 57% |
| viewpoint | 100% | 91% | 64% | 73% |
| protagonist changes | 100% | 73% | 91% | 82% |
| ending: answered | 100% | 100% | 100% | 100% |
| ending: outcome | 100% | 91% | 91% | 100% |
| ending: late_reveal | 100% | 82% | 91% | 91% |
| ending: realisation | 100% | 73% | 82% | 73% |
| ending: self_caused | 100% | 82% | 82% | 100% |
| ending: defeats_intent | 100% | 91% | 91% | 100% |
| question kind | 100% | 45% | 82% | 64% |
| opposition | 100% | 82% | 82% | 82% |
| question answered at | 100% | 82% | 82% | 82% |
| main turn kind | 100% | 91% | 64% | 73% |
| twist | 100% | 73% | 73% | 91% |
| all turns | 100% | 80% | 78% | 89% |

## Per story

| Story | Pilot | Repeat | Claude | OpenAI |
| --- | --- | --- | --- | --- |
| a-case-of-identity | ET; 2 scenes, 5 reveals, 4 details |  |  |  |
| a-doctors-visit | EE; 13 scenes, 3 reveals, 4 details |  |  |  |
| a-man-and-some-others | EI; 4 scenes, 3 reveals, 4 details |  |  |  |
| a-painful-case | EE; 14 scenes, 5 reveals, 4 details |  |  |  |
| a-scandal-in-bohemia | ET; 11 scenes, 5 reveals, 4 details |  |  |  |
| adventure | EE; 12 scenes, 5 reveals, 4 details |  |  |  |
| an-upheaval | ET; 5 scenes, 5 reveals, 4 details |  |  |  |
| araby | EE; 14 scenes, 4 reveals, 4 details | EE; 14 scenes, 4 reveals, 4 details | EE; 8 scenes, 4 reveals, 4 details | EE; 15 scenes, 3 reveals, 3 details |
| at-the-cadian-ball | ET; 8 scenes, 4 reveals, 4 details |  |  |  |
| beyond-the-bayou | EE; 8 scenes, 5 reveals, 4 details | EE; 8 scenes, 5 reveals, 4 details | EE; 7 scenes, 5 reveals, 4 details | EE; 11 scenes, 3 reveals, 4 details |
| cask-of-amontillado | EH; 6 scenes, 5 reveals, 4 details | EH; 6 scenes, 5 reveals, 4 details | EH; 4 scenes, 5 reveals, 4 details | EH; 5 scenes, 4 reveals, 3 details |
| desirees-baby | ET; 6 scenes, 4 reveals, 4 details | ET; 6 scenes, 4 reveals, 4 details | ET; 8 scenes, 4 reveals, 4 details | ET; 9 scenes, 4 reveals, 4 details |
| eveline | EE; 2 scenes, 5 reveals, 4 details | EE; 2 scenes, 5 reveals, 4 details | EI; 2 scenes, 4 reveals, 4 details | EE; 2 scenes, 3 reveals, 2 details |
| flush-of-gold | ET; 3 scenes, 5 reveals, 4 details |  |  |  |
| hands | ET; 4 scenes, 5 reveals, 4 details | ET; 4 scenes, 5 reveals, 4 details | EX; 6 scenes, 5 reveals, 4 details | ET; 8 scenes, 5 reveals, 4 details |
| her-first-ball | EE; 7 scenes, 3 reveals, 4 details |  |  |  |
| interlopers | ET; 2 scenes, 6 reveals, 4 details | ET; 2 scenes, 6 reveals, 4 details | ET; 2 scenes, 5 reveals, 4 details | ET; 2 scenes, 3 reveals, 3 details |
| ionitch | ET; 23 scenes, 5 reveals, 4 details |  |  |  |
| la-belle-zoraide | EX; 12 scenes, 5 reveals, 4 details |  |  |  |
| laura | EH; 7 scenes, 4 reveals, 4 details |  |  |  |
| life-of-ma-parker | EE; 4 scenes, 4 reveals, 4 details |  |  |  |
| lost-face | EX; 1 scenes, 4 reveals, 4 details |  |  |  |
| madame-celestins-divorce | EX; 7 scenes, 3 reveals, 4 details |  |  |  |
| miss-brill | ET; 2 scenes, 4 reveals, 4 details | ET; 2 scenes, 4 reveals, 4 details | EE; 2 scenes, 3 reveals, 4 details | EE; 2 scenes, 3 reveals, 4 details |
| mother | EI; 9 scenes, 5 reveals, 4 details |  |  |  |
| mrs-bullfrog | ET; 6 scenes, 4 reveals, 4 details |  |  |  |
| open-window | ET; 3 scenes, 4 reveals, 4 details | ET; 3 scenes, 4 reveals, 4 details | ET; 2 scenes, 3 reveals, 4 details | ET; 3 scenes, 3 reveals, 4 details |
| paper-pills | EX; 6 scenes, 3 reveals, 3 details |  |  |  |
| piece-of-string | EE; 15 scenes, 4 reveals, 4 details | EE; 15 scenes, 4 reveals, 4 details | EE; 9 scenes, 4 reveals, 4 details | EE; 18 scenes, 4 reveals, 3 details |
| roger-malvins-burial | ET; 13 scenes, 4 reveals, 4 details |  |  |  |
| tell-tale-heart | EE; 6 scenes, 5 reveals, 4 details | EE; 6 scenes, 5 reveals, 4 details | EI; 3 scenes, 5 reveals, 4 details | EE; 5 scenes, 4 reveals, 1 details |
| that-spot | ET; 15 scenes, 5 reveals, 4 details |  |  |  |
| the-adventure-of-the-speckled-band | ET; 9 scenes, 5 reveals, 4 details |  |  |  |
| the-birthmark | ET; 6 scenes, 5 reveals, 4 details |  |  |  |
| the-black-cat | ET; 10 scenes, 6 reveals, 4 details |  |  |  |
| the-boarding-house | EO; 5 scenes, 5 reveals, 4 details |  |  |  |
| the-facts-in-the-case-of-m-valdemar | ET; 9 scenes, 5 reveals, 4 details |  |  |  |
| the-happy-prince | ET; 17 scenes, 4 reveals, 4 details |  |  |  |
| the-masque-of-the-red-death | ET; 5 scenes, 3 reveals, 4 details |  |  |  |
| the-nightingale-and-the-rose | EI; 7 scenes, 4 reveals, 4 details |  |  |  |
| the-open-boat | EE; 6 scenes, 5 reveals, 3 details |  |  |  |
| the-red-headed-league | ET; 9 scenes, 5 reveals, 4 details |  |  |  |
| the-schartz-metterklume-method | ET; 7 scenes, 4 reveals, 4 details |  |  |  |
| the-singing-lesson | ET; 4 scenes, 3 reveals, 4 details |  |  |  |
| the-sisters | EO; 6 scenes, 6 reveals, 4 details |  |  |  |
| the-story-teller | EH; 2 scenes, 4 reveals, 4 details |  |  |  |
| the-well | EI; 6 scenes, 4 reveals, 4 details |  |  |  |
| the-white-seal | EH; 18 scenes, 5 reveals, 4 details |  |  |  |
| toomai-of-the-elephants | EH; 11 scenes, 5 reveals, 4 details |  |  |  |
| trust | ET; 18 scenes, 5 reveals, 4 details |  |  |  |
