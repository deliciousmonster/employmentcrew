From the owner's approved base resume (`base.resume` in the answers below) and the text of the resume they gave
(`resume.text`), write one YAML mapping with two keys:

- `voice_md`: the whole of their voice file, in exactly this shape:

  ```
  # The owner's voice

  The owner-specific half of the crew's employment voice. The crew's `knowledge/voice.md` holds
  the rules for every owner; this file holds what is true of this owner's writing and wins where it is
  more specific. Onboard and Interview fill it from the owner's own words.

  ## Approved summary

  Approved <today, YYYY-MM-DD>:

  > <the base resume's summary, quoted exactly>

  ## Diction

  <how they write, from their own resume text: register, the words they use and avoid>

  ## Pedigree

  <the names that carry their weight: employers, customers, publications, as the bank names them>
  ```

- `phrases`: the cover letters' key phrases, one for the title `{target.title}`: a list of one mapping, `id` (the
  title in lowercase letters, digits and dashes), `use` (the title), `facts` (the ids of the bank facts it rests on)
  and `text` (one sentence a letter's second paragraph can open with, taken from the approved summary).

Describe only what their own words show; claim nothing the bank doesn't hold.
