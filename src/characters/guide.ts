import type { FighterDef, MoveId } from '../combat/types';
/** What each power does, in plain words. Shown while choosing a fighter and on the card before every match. */
type G = { powers: [string, string, string]; plan: string };
export const GUIDE: Record<string, G> = {
  zaryab: { powers: ['A burning hook. The flames keep hurting after it lands.', 'Throws a fireball that knocks them off their feet.', 'A ring of fire erupts around him and launches them.'], plan: 'Stay close and keep swinging. His fire punishes anyone who only blocks.' },
  aya: { powers: ['An open palm strike that slows them down.', 'Freezes the floor in front of her. Step on it and you are stuck.', 'A wall of ice crosses the whole ring.'], plan: 'Lay ice first, then let them walk into it.' },
  dorian: { powers: ['A body blow with a shockwave. Safe even when it is blocked.', 'Hits the floor. The shockwave runs along the ground, so jump or crouch block.', 'Twelve punches without a breath.'], plan: 'Walk them to the edge and never let them out.' },
  seoyeon: { powers: ['Dashes across the ring in a flash and strikes.', 'An electric kick that stuns them long enough for a free combo.', 'Calls lightning down where they stand.'], plan: 'Hit from far away, then leave before they answer.' },
  matteo: { powers: ['Steps out of the smoke behind you, already cutting.', 'Throws smoke, is gone for a moment, and comes back at your side.', 'Draws once and cuts five times before you hear it.'], plan: 'F draws the katana. Longer reach, harder blows; J and K after a step back turn a blow aside.' },
  camille: { powers: ['Vanishes, then strikes from behind.', 'Her shadow attacks on its own while she closes in.', 'The lights go out. Five hits come from the dark.'], plan: 'Never be where they are looking.' },
  vikram: { powers: ['His metal arm drags them to him from a distance.', 'A full power steel punch that sends them flying.', 'Scrap metal circles him and tears through them.'], plan: 'Pull them in with one power, finish with the other.' },
  titan: { powers: ['Drives through a blow and rams them with a charged fist.', 'Both fists into the floor. Jump, or fall.', 'The core opens and lightning takes the whole arena.'], plan: 'Walk through one hit to land yours. It hurts more.' },
  vorga: { powers: ['One whole turn with a wing held out. It takes a hit and keeps turning.', 'Drops his whole weight. The floor carries it to them.', 'A storm of feathers tears at everything around him.'], plan: 'You reach further than anybody. Keep them at the end of your arm.' },
  drakor: { powers: ['A grab from a long way off that blocking does not stop.', 'A spear of crimson light.', 'He takes them by the throat, and then the real fight starts.'], plan: 'Make them block, then grab them.' },
  magnar: { powers: ['A molten fist that nothing can interrupt. It burns.', 'Splits the ground towards them.', 'Calls the volcano up under their feet.'], plan: 'You are slow. Let them come, take one hit, and end it with one of yours.' },
  volt: { powers: ['Is suddenly on the other side of them, already hitting.', 'Slaps the floor. The current runs to their feet, so they must jump.', 'Eight blows from eight sides, faster than they can turn.'], plan: 'Touch them and leave. One clean hit on you costs more than three of yours.' },
  iron: { powers: ['Runs straight through a hit with his shoulder first.', 'Pulls a wall of iron out of the ground. It stops fireballs too.', 'Both fists into the earth. The ground hits them, then the wave does.'], plan: 'Take the hit, keep walking. They run out of room before you run out of iron.' },
  star: { powers: ['A flying knee that covers half the ring and lifts them.', 'Calls a star down on the spot where they stand.', 'Seven strikes in one breath, and the eighth from the sky.'], plan: 'Get close and stay there. Your elbows are faster than their hands.' },
  rime: { powers: ['The fist freezes before it falls. It takes a hit and slows them.', 'Three javelins of ice, one after the other.', 'Everything stops. Then it breaks.'], plan: 'Slow them down first. After that you have all the time there is.' },
  beast: { powers: ['Leaps across the ring with both claws out.', 'A roar that knocks them over and slows them.', 'He lets go of the last of the man, and stays that way for a while.'], plan: 'Do not stop. He heals no wounds and guards badly, so give them no turn.' },
  thiago: { powers: ['A rising kick on a gust of wind. Follow up in the air.', 'A fast kick that also makes him quicker for four seconds.', 'Three spinning kicks inside a tornado.'], plan: 'Keep moving. Speed is his best weapon.' },
  lin: { powers: ['A counter. If they hit her now, they are the one who falls.', 'Makes gravity heavy around them. They slow down and cannot jump.', 'Lifts them off the ground, then drops them.'], plan: 'Wait for the attack, then turn it around.' },
  nadia: { powers: ['Raises a wall of sand that knocks them back.', 'Turns the floor to quicksand and holds their feet.', 'A sandstorm that covers the ring.'], plan: 'Control the ground and make them come to you.' },
  ahmed: { powers: ['Splits the ground with one punch.', 'A golden blast that knocks them down.', 'Golden lightning ends the show.'], plan: 'He has no weak side. Neither do you, once you have him.' },
};
export const POWERS: MoveId[] = ['special1', 'special2', 'ultimate'];
export const powersOf = (f: FighterDef) => POWERS.map((id, i) => ({ id, name: f.moves[id].name, cost: f.moves[id].cost ?? 0, text: GUIDE[f.id].powers[i] }));
/** One honest hint per opponent. Each was checked by playing hundreds of matches with that plan (tests/players/plans.ts). */
export const BEAT: Record<string, string> = {
  zaryab: 'He swings first and swings a lot. Block, then hit back while he recovers. Sweeps catch him too.',
  aya: 'She hides behind her guard. Block her attack, then walk in and throw her.',
  dorian: 'Do not trade punches with a boxer. Block until his string ends, then answer.',
  seoyeon: 'Her kicks are fast but leave her open. Block or sidestep, then strike.',
  matteo: 'The sword is long but slow to come back. Block the big cuts, then hit. When the smoke goes up, turn or jump back.',
  camille: 'She steps around you and goes for the legs. Crouch block the low kicks and wait for the big one.',
  vikram: 'He is heavy on his feet. Block his punch, then sweep or throw him.',
  titan: 'It walks through single hits. Block the big fist, then hit twice. Jump when both arms go up.',
  vorga: 'His arms are longer than your legs. Get right up to him and stay there.',
  drakor: 'Blocking does not stop his grab. Step back or jump when he reaches out.',
  magnar: 'He is slow. Hit first, step aside, and never trade blows with him.',
  volt: 'He is quick and he breaks easily. Hold your guard until he stops, then hit once, hard.',
  iron: 'Single blows bounce off him. Throw him, or wait for the big swing and answer twice.',
  star: 'Close up she always wins. Keep her at the end of your leg.',
  rime: 'He starts slowly. Strike before the fist comes down, and jump when his hands go to the floor.',
  beast: 'He forgets to guard. Block the claws, then answer. He will not see it coming.',
  thiago: 'He attacks low. Watch his legs, crouch block, and answer when the spin ends.',
  lin: 'She waits for you to punch. Do not feed her counter. Block, or throw her.',
  nadia: 'She wants distance. Get close, block once, and throw.',
  ahmed: 'When he leaves the ground, watch the shadow and step aside. While he gathers his strength, a heavy blow stops him. Never use the same attack three times.',
};
