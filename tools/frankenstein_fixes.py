"""Slips in our Frankenstein text (the 1831 edition), corrected by comparing it with Project Gutenberg #42324, another copy
of that edition. Each pair is (ours, 1831). build_books.py applies them; books/frankenstein/read.json already has them.
They only change words inside a paragraph: the paragraphs must keep their number and order, because reading positions
and the audio sections count them."""
FIXES = [
    ('as a most severe evil, I have no friend', 'as a most severe evil. I have no friend'),
    ('Swiss home —the sublime', 'Swiss home—the sublime'),
    ('is a chimera but these', 'is a chimera. But these'),
    ('such the words of the fate', 'such the words of fate'),
    ('professions I never', 'professions; I never'),
    ('history, therefore in a few words', 'history, therefore, in a few words'),
    ('in the ramble of this nature', 'in the rambles of this nature'),
    ('confide in him that event', 'confide to him that event'),
    ('how sincerely you did love me', 'how sincerely did you love me'),
    ('marrying a lively', 'marrying a very lively'),
    ('her expression continually', 'her expressions continually'),
    ('and thus he should open', 'as thus he should open'),
    ('murder’s finger', 'murderer’s finger'),
    ('receiving new from', 'receiving news from'),
    ('succeeded the joy', 'succeeded to the joy'),
    ('more a murdered that could destroy radiant', 'more a murderer that could destroy such radiant'),
    ('dared no advance', 'dared not advance'),
    ('prevent her but', 'prevent her; but'),
    ('waited for a long time', 'waited for him a long time'),
    ('saw the lightning playing', 'saw the lightnings playing'),
    ('destroyed the fair child', 'destroyed that fair child'),
    ('the works of my own hands at my bedside', 'the work of my own hands alive at my bedside'),
    ('passed in a dream', 'passed as a dream'),
    ('hastened to welcome me: “Welcome', 'hastened to welcome me. He expressed a sorrowful delight to see me: “Welcome'),
    ('and here I named', 'and her I named'),
    ('suddenly become so capable', 'suddenly become capable'),
    ('He then related', 'He related'),
    ('ungratitude', 'ingratitude'),
    ('smiling home all was', 'smiling home—all was'),
    ('one of your enemies, I believed', 'one of your enemies; I believed'),
    ('with your creation, come on', 'with your creation; come on'),
    ('behind your snowy precipices', 'behind yon snowy precipices'),
    ('This hovel however, joined', 'This hovel, however, joined'),
    ('Good night sweet Safie', 'Good night, sweet Safie'),
    ('alike averse to', 'alike adverse to'),
    ('distant evil, benevolence', 'distant evil; benevolence'),
    ('deserted creature, I look', 'deserted creature; I look'),
    ('to whose knees I clung, in a transport', 'to whose knees I clung: in a transport'),
    ('when he condemns me', 'when he contemns me'),
    ('country town', 'county town'),
    ('creature on earth', 'creature of earth'),
    ('saw scenes which', 'saw the scenes which'),
    ('blue seasons of the south', 'blue seas of the south'),
    ('call on the names of', 'call on the manes of'),
    ('expedition? “And wherefore', 'expedition? And wherefore'),
    ('‘By your language, stranger', '“‘By your language, stranger'),
    ('Explanation! You may possibly', '“Explanation! You may possibly'),
]


def fix_frankenstein(ps):
    out = []
    for p in ps:
        for a, b in FIXES:
            if b not in p:
                p = p.replace(a, b)
        out.append(p)
    return out
