/* ================= SPOKEN INSTRUCTIONS (issue #135) =================
   One short line per start screen and per kind of exercise, so children who cannot read hear what to do.
   Each line becomes an item `ins_<key>` (kind 'ins'): helpers record it like any other entry (recorder → “Instructions”).
   Format: key|picture|English|Dholuo. The picture is shown in the recorder (it needs a file in pics/noto/).
   The Dholuo stays EMPTY here: the Dholuo super-helper writes it in the app (✎, the normal correction flow) and records it. Never invent Dholuo; never rename a key (recordings depend on it).
   Which line goes with which exercise: insKey() in app_session.js. Feedback after a single answer is not here.
   The result screen (VIEWS.res) plays one line once: book_done for the first booklet passed (#162), try_again when the
   lesson is not passed yet, otherwise well_done (#29). guest plays once when the guest door opens (#314). */
const INS_LINES = `animal|🦁|Choose your animal.|
name|✏️|Write your name if you like. Or tap the arrow.|
way_new|🐥|I am new: listen first, then learn to read.|
way_read|📖|I can read: start with words.|
way_luo|🔁|I speak English and want to learn Dholuo.|
meet|👀|Look and listen.|
tap_pic|👆|Tap the picture you hear.|
read_pic|👆|Read the word. Tap its picture.|
pic_word|👆|Look at the picture. Tap its word.|
tap_word|👆|Listen. Tap what you hear.|
same|👆|Tap the one that means the same.|
order|🧩|Put the pieces in order.|
match|🔗|Match the pairs.|
say|🗣️|Listen, then say it yourself.|
letter|🔤|A new letter. Listen, and trace it with your finger.|
trace|✍️|Trace it with your finger.|
write|✍️|Write it yourself.|
type|⌨️|Type the word.|
kb|⌨️|Spell the word with the letters.|
question|❓|Listen and answer.|
first|👆|Which picture starts with this sound?|
cap|👆|Find the small letter for the big letter.|
cap_name|👆|Which name starts with this letter?|
count|👆|Count them. Tap the number.|
find|🔍|Find all of them.|
blend|🔗|Tap a sound. Hear the sounds join.|
tf|✅|Is it right or wrong?|
booklet|📖|Read the little book.|
check|⏱️|Tap as many as you can.|
book_done|📖|You read your first little book!|
well_done|⭐|Well done!|
try_again|💪|Try once more – you are getting it!|
guest|🎤|Look at the picture. Say its word. Then listen.|`;
