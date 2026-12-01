# Story Builder

Story Builder writes short stories with AI and tests whether the structure of
well-regarded stories can make them better. These terms are agreed with the owner one at a
time.

## Story structure

**Blueprint**:
One story's structure, recorded in codes and numbers with no story content: no names,
wording, events or facts. It can be taken from an existing story, and a new story can be
written from it.
_Avoid_: Story codebook, encoding, structural definition, skeleton, metadata record

**Codebook**:
The shared list of codes that every blueprint is written in, such as the code for an
inciting incident. It has a version number, and a new version is released only
deliberately.
_Avoid_: Vocabulary, schema, legend

**Marker**:
One coded item in a blueprint. It covers a stretch of the story, such as a scene, or
marks a single point, such as a character's first appearance.
_Avoid_: Event, beat, element, tag

**Position**:
Where a marker falls in a story, in thousandths of the way through by word count: 0 is
the start and 1000 the end. A marker covering a stretch has a start and an end position.
_Avoid_: Location, offset, paragraph number, percentage

**Encoding**:
Turning an existing story into its blueprint: reading the story and recording only its
structure.
_Avoid_: Mapping, defining, extracting, breaking down

**Decoding**:
Writing a new story from a blueprint, with characters, events and wording invented to fit
its structure. Decoding never recovers the story the blueprint was encoded from.
_Avoid_: Building, rendering, generating from a blueprint

**Brief**:
A story idea that supplies the content for a new story: its premise, main characters and
target length. Decoding takes a blueprint and a brief; the blueprint sets all the
structure, the ending included, and the brief only the content.
_Avoid_: Story idea, prompt, premise

**Round trip**:
The check that decoding kept a blueprint's structure: decode the blueprint, encode the new
story, and compare the two blueprints.
_Avoid_: Faithfulness check, re-encoding, fidelity test
