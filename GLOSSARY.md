# Snake 2P

A two-player Snake duel for two humans sharing one Windows machine: two snakes compete in a walled arena until one wins or the match ties.

## Language

**Player**:
A human controlling one **Snake**, identified by a name typed before each **Match**.
_Avoid_: User, participant

**Player Name**:
The name a **Player** enters on the name-entry screen; shown in the HUD and the result.
_Avoid_: Username, handle

**Snake**:
A **Player**'s serpent in the **Arena**; starts at length 3 and grows by 1 for each **Fruit** eaten. Moves one cell per tick, cannot reverse into itself.
_Avoid_: Serpent character, avatar

**Head**:
The leading segment of a **Snake**; every collision outcome is judged by what its **Head** touches.

**Body**:
The trailing segments of a **Snake**. A **Head** that touches an opposing **Body** loses the **Match**; a **Head** may pass through its own **Body** anywhere, and through an opposing **Body** on a **Grass Patch** or while an **Aura** is active.
_Avoid_: Tail

**Arena**:
The 91×52-cell playing field, bounded by solid **Walls**, dotted with **Grass Patches**, holding the single active **Fruit** and any active **Power-up**.
_Avoid_: Board, field, map

**Wall**:
The solid boundary of the **Arena**; a **Head** touching a **Wall** dies and its **Player** loses the **Match**.

**Grass Patch**:
A translucent safe zone inside the **Arena** where snake-vs-snake contact doesn't end the **Match**: **Heads** pass over each other and through opposing **Bodies** there.
_Avoid_: Safe zone, safe tile

**Fruit**:
The single food item in the **Arena** at any time (banana, apple, bunch of grapes, pineapple, …); the **Snake** whose **Head** eats it grows by 1.
_Avoid_: Food, pellet, item

**Power-up**:
A rare consumable that appears randomly in the **Arena**; eating it lets that **Snake** pass through the opposing **Body** for 10 seconds, shown by an **Aura**.
_Avoid_: Bonus, pickup, item

**Aura**:
The visible glow marking a **Snake** whose **Power-up** effect is active.

**Match**:
One round of play, from naming the players to a winner or a **Tie**; the result is shown, then any key returns to the menu.
_Avoid_: Game, round, session

**Tie**:
A **Match** outcome where both **Heads** meet head-on away from **Grass** and both die; no **Player** wins.
_Avoid_: Draw, stalemate