# The site's transliteration convention

Written down after the 2026-12-19 review, so the next person does not have to rediscover it. Every rule below is checkable against rows the site already publishes.

## ч

`ч` is always the digraph **ت + ش**, with a sukun on the ت when it follows a vowel.

| Word | Transliteration | Where |
|---|---|---|
| сейчас | سِيتْشَاسْ | dozens of phrases |
| очень | أُوتْشِنْ | dozens of phrases |
| четыре | تْشِيتِيرِي | the numbers page |
| чай | تشَايْ | restaurant |

Word-initial `ч` takes **no** sukun, because the syllable starts with the digraph: `Чаевые` is `تشَايِڤِىِ`, `Чек` is `تشِيكْ`. Eleven published rows start with it and none of them carries a mark.

Counted in the published corpus: **107 internal occurrences with a sukun, 11 word-initial without one, and one exception that is a defect, not a variant** (see карточка below). There is no row anywhere with a bare ت before ش inside a word.

## A final й

After a vowel, a final `й` is written **ي**: `рублей` رُوبْلِييْ, `чай` تشَايْ, `мой` مُويْ.

The adjectival endings **-ый** and **-ий** drop it: `медленный` مِيدْلِينْنِي, `спокойный` سْپَاكُوَيْنِى. All six published adjective pages do this, and it is an exception written down here rather than a mistake to be corrected later.

## о

A stressed `о` is written **و**. An unstressed `о` reduces to **ا**.

| Word | Transliteration | Note |
|---|---|---|
| жарко | ژَارْكَا | final о unstressed |
| готово | گَاتُوڤَا | both о reduced |
| шумно | شُومْنَا | first о stressed, second reduced |
| восемнадцать | ڤَاسِيمْنَاتْسَاتْ | first о reduced |
| ноль | نُولْ | single syllable, stressed |

## -десят and десять

`десять` is short: دْيِسْيَتْ. Every `-десят` ends the same way: `пятьдесят` پِتْدِيسْيَتْ, `семьдесят` سِيمْدِيسْيَتْ, and inside a compound too: `двести пятьдесят` دْڤِيسْتِي پِتْدِيسْيَتْ.

## Unstressed я in the numbers

`девять` دْيِڤِيتْ, `девятнадцать` دِڤِتْنَاتْسَاتْ, `девяносто` دِڤِينُوسْتَا. The я is [и] when unstressed, not يَا.

## Final в

A final `в` is devoiced to **ف**: `долларов` دُولَّارَافْ, as `хлеб` shows for б. A doubled consonant takes a shadda: the л in `долларов` is دُولَّارَافْ.

## Punctuation

A transliteration carries none. No trailing `.`, `?` or `،`. The question mark lives in the Arabic meaning, not in the pronunciation.

## Codepoints

The corpus uses exactly five diacritics and nothing else: sukun U+0652 (2,654), fatha U+064E (2,100), kasra U+0650 (1,847), damma U+064F (1,063), shadda U+0651 (69).

**There is no second sukun variant.** The suspicion that the corpus writes the sukun between ت and ش two different ways turned out to be one fatha, in one row: `карточка` was published as `كَارْتَشْكَا`, where the ч collapsed into a bare ش and the word read "kartashka". That is a sound error, not a convention, and fixing it leaves the corpus with a single mark, U+0652, in all 107 internal positions.

Corrected: `كَارْتَاتْشْكَا`, on both pages the row appears on.

## The two rows that were wrong and are now right

| Row | Was | Now | Rule |
|---|---|---|---|
| `карточка` (h06 and hotel-reception-006) | كَارْتَشْكَا | كَارْتَاتْشْكَا | ч collapsed into ش |
| `жарко` (cmp-012) | ژَارْكُو | ژَارْكَا | final unstressed о |
