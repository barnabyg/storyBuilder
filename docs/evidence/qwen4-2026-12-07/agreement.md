# Blueprint format study: agreement between encodings

Each cell is the average agreement over the stories both sets encoded, from 0% to 100%. Positions match within 100 thousandths and scene breaks within 50. Reveals and details are matched both ways. SBF1's scene roles are folded into the draft's six, and its reveals are its major ones.

| Field | Moe / Claude (11) | Dense / Claude (11) | Moe / OpenAI (11) | Dense / OpenAI (11) |
| --- | --- | --- | --- | --- |
| scene breaks | 85% | 68% | 87% | 70% |
| scene roles (six) | 73% | 66% | 64% | 55% |
| climax | 73% | 64% | 73% | 73% |
| main turn | 82% | 73% | 73% | 82% |
| ending code | 64% | 73% | 91% | 82% |
| key reveals | 90% | 79% | 84% | 71% |
| details | 59% | 57% | 59% | 50% |
| viewpoint | 91% | 82% | 64% | 73% |
| protagonist changes | 73% | 73% | 91% | 91% |
| ending: answered | 100% | 100% | 100% | 100% |
| ending: outcome | 91% | 100% | 91% | 100% |
| ending: late_reveal | 82% | 82% | 91% | 91% |
| ending: realisation | 73% | 91% | 82% | 82% |
| ending: self_caused | 82% | 91% | 82% | 91% |
| ending: defeats_intent | 91% | 82% | 91% | 82% |
| question kind | 45% | 55% | 82% | 73% |
| opposition | 82% | 73% | 82% | 64% |
| question answered at | 82% | 73% | 82% | 64% |
| main turn kind | 91% | 82% | 64% | 91% |
| twist | 73% | 73% | 73% | 82% |
| all turns | 80% | 83% | 78% | 92% |

## Per story

| Story | Moe | Dense | Claude | OpenAI |
| --- | --- | --- | --- | --- |
| araby | EE; 14 scenes, 4 reveals, 4 details | EE; 15 scenes, 5 reveals, 3 details | EE; 8 scenes, 4 reveals, 4 details | EE; 15 scenes, 3 reveals, 3 details |
| beyond-the-bayou | EE; 8 scenes, 5 reveals, 4 details | EE; 6 scenes, 3 reveals, 4 details | EE; 7 scenes, 5 reveals, 4 details | EE; 11 scenes, 3 reveals, 4 details |
| cask-of-amontillado | EH; 6 scenes, 5 reveals, 4 details | ET; 5 scenes, 4 reveals, 4 details | EH; 4 scenes, 5 reveals, 4 details | EH; 5 scenes, 4 reveals, 3 details |
| desirees-baby | ET; 6 scenes, 4 reveals, 4 details | ET; 6 scenes, 3 reveals, 4 details | ET; 8 scenes, 4 reveals, 4 details | ET; 9 scenes, 4 reveals, 4 details |
| eveline | EE; 2 scenes, 5 reveals, 4 details | EE; 2 scenes, 5 reveals, 3 details | EI; 2 scenes, 4 reveals, 4 details | EE; 2 scenes, 3 reveals, 2 details |
| hands | ET; 4 scenes, 5 reveals, 4 details | ET; 8 scenes, 5 reveals, 4 details | EX; 6 scenes, 5 reveals, 4 details | ET; 8 scenes, 5 reveals, 4 details |
| interlopers | ET; 2 scenes, 6 reveals, 4 details | ET; 1 scenes, 4 reveals, 4 details | ET; 2 scenes, 5 reveals, 4 details | ET; 2 scenes, 3 reveals, 3 details |
| miss-brill | ET; 2 scenes, 4 reveals, 4 details | EE; 3 scenes, 2 reveals, 3 details | EE; 2 scenes, 3 reveals, 4 details | EE; 2 scenes, 3 reveals, 4 details |
| open-window | ET; 3 scenes, 4 reveals, 4 details | ET; 1 scenes, 4 reveals, 4 details | ET; 2 scenes, 3 reveals, 4 details | ET; 3 scenes, 3 reveals, 4 details |
| piece-of-string | EE; 15 scenes, 4 reveals, 4 details | EE; 8 scenes, 4 reveals, 4 details | EE; 9 scenes, 4 reveals, 4 details | EE; 18 scenes, 4 reveals, 3 details |
| tell-tale-heart | EE; 6 scenes, 5 reveals, 4 details | EI; 6 scenes, 3 reveals, 3 details | EI; 3 scenes, 5 reveals, 4 details | EE; 5 scenes, 4 reveals, 1 details |
