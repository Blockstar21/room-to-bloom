// The clients. One for now: Marian and the beach cottage.
export const JOBS = { cottage: { id: 'cottage', room: 'cottage', client: 'Marian Whitlock', first: 'Marian', place: 'Beach cottage, living room', budget: 7500, view: 1,
  hello: [['warm', "You must be the designer. Come in, come in. I'm Marian."], ['calm', 'This was my aunt’s cottage. She left it to me, wallpaper and all.'], ['think', 'I was a school librarian for thirty-one years. I have had enough of fluorescent light.'], ['glad', 'I want it to feel like the water outside. Soft. But please, no anchors and no rope.'], ['warm', 'Four of us meet on Thursdays, so I need room to sit and talk. And a good lamp by a chair, for reading.'], ['calm', 'I have put aside $7,500. You don’t have to spend all of it.']],
  wishes: ['Soft colors from the sea, nothing nautical', 'Seats for four, turned toward each other', 'A chair with a good reading light', 'The view of the water kept open'],
  open: t => t > .8 ? ['joy', 'Oh. Oh, look at it.'] : t > .6 ? ['glad', 'Well, look at this. It’s a different house.'] : ['warm', 'You’ve been busy in here. Let me walk around a minute.'],
  dusk: 'Now let me see it in the evening.',
  close: t => t > .8 ? ['joy', 'I’m going to sit right there tonight and finish my book.'] : t > .6 ? ['glad', 'I can see myself living in this. Thank you.'] : ['warm', 'It’s a good start. Would you stay and keep going a little?'] } };
export const GRADE = t => t > .85 ? 'In full bloom' : t > .7 ? 'Blooming' : t > .5 ? 'Coming into bud' : 'First green shoots';
