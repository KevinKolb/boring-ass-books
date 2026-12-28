#!/usr/bin/env python3
"""Add title and author text to the cover artwork (same look as the Frankenstein cover).
Usage: python3 tools/make_covers.py   (reads art from tools/cover_art/, writes assets/*-cover.jpg)"""
import sys, glob
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / 'tools' / 'cover_art'
ART_FILE = {"david-copperfield": "David-Copperfield-original-art.png", "the-worst-journey-in-the-world": "The-Worst-Journey-in-the-World-original-art.png", "the-celtic-twilight": "The-Celtic-Twilight-original-art.png", "a-tale-of-two-cities": "A-Tale-of-Two-Cities-original-art.png", "my-man-jeeves": "My-Man-Jeeves-original-art.png", "the-blue-fairy-book": "The-Blue-Fairy-Book-original-art.png", "the-poems-of-emily-dickinson": "The-Poems-of-Emily-Dickinson-original-art.png", "the-iliad": "The-Iliad-original-art.png", "the-elements-of-style": "The-Elements-of-Style-original-art.png", "a-room-with-a-view": "A-Room-with-a-View-original-art.png", "the-canterville-ghost": "The-Canterville-Ghost-original-art.png", "south": "South-original-art.png", "the-diary-of-a-nobody": "The-Diary-of-a-Nobody-original-art.png", "the-enchanted-april": "The-Enchanted-April-original-art.png", "aesop-s-fables": "Aesop-s-Fables-original-art.png", "the-man-who-was-thursday": "The-Man-Who-Was-Thursday-original-art.png", "spoon-river-anthology": "Spoon-River-Anthology-original-art.png", "life-on-the-mississippi": "Life-on-the-Mississippi-original-art.png", "the-lost-world": "The-Lost-World-original-art.png", "on-the-origin-of-species": "On-the-Origin-of-Species-original-art.png", "soards-guide-book-of-new-orleans": "Soards-Guide-Book-of-New-Orleans-original-art.png", "the-times-picayune-guide-to-new-orleans": "The-Times-Picayune-Guide-to-New-Orleans-original-art.png", "norman-s-new-orleans-and-environs": "Norman-s-New-Orleans-and-Environs-original-art.png", "the-phantom-of-the-opera": "The-Phantom-of-the-Opera-original-art.png", "the-federalist-papers": "The-Federalist-Papers-original-art.png", "the-red-house-mystery": "The-Red-House-Mystery-original-art.png", "a-child-s-garden-of-verses": "A-Child-s-Garden-of-Verses-original-art.png", "sense-and-sensibility": "Sense-and-Sensibility-original-art.png", "leaves-of-grass": "Leaves-of-Grass-original-art.png", "the-story-of-doctor-dolittle": "The-Story-of-Doctor-Dolittle-original-art.png", "frankenstein": "Frankenstein-original-art.png", "dracula": "Dracula-original-art.png", "moby-dick": "Moby-Dick-original-art.png", "the-strange-case-of-dr-jekyll-and-mr-hyde": "The-Strange-Case-of-Dr-Jekyll-and-Mr-Hyde-original-art.png", "walden": "Walden-original-art.png", "wuthering-heights": "Wuthering-Heights-original-art.png", "peter-pan": "Peter-Pan-original-art.png", "great-expectations": "Great-Expectations-original-art.png", "the-picture-of-dorian-gray": "The-Picture-of-Dorian-Gray-original-art.png", "the-wonderful-wizard-of-oz": "The-Wonderful-Wizard-of-Oz-original-art.png", "carmilla": "Carmilla-original-art.png", "the-time-machine": "The-Time-Machine-original-art.png", "alice-s-adventures-in-wonderland": "Alices-Adventures-in-Wonderland-original-art.png", "the-wind-in-the-willows": "The-Wind-in-the-Willows-original-art.png", "the-secret-garden": "The-Secret-Garden-original-art.png", "grimms-fairy-tales": "Grimms-Fairy-Tales-original-art.png", "the-adventures-of-sherlock-holmes": "The-Adventures-of-Sherlock-Holmes-original-art.png", "a-christmas-carol": "A-Christmas-Carol-original-art.png", "treasure-island": "Treasure-Island-original-art.png", "the-great-gatsby": "The-Great-Gatsby-original-art.png", "winnie-the-pooh": "Winnie-the-Pooh-original-art.png", "tarzan-of-the-apes": "Tarzan-of-the-Apes-original-art.png", "the-adventures-of-tom-sawyer": "The-Adventures-of-Tom-Sawyer-original-art.png", "adventures-of-huckleberry-finn": "Adventures-of-Huckleberry-Finn-original-art.png", "meditations": "Meditations-original-art.png", "don-quixote": "Don-Quixote-original-art.png", "around-the-world-in-80-days": "Around-the-World-in-80-Days-original-art.png", "the-count-of-monte-cristo": "The-Count-of-Monte-Cristo-original-art.png", "crime-and-punishment": "Crime-and-Punishment-original-art.png", "through-the-looking-glass": "Through-the-Looking-Glass-original-art.png", "pinocchio": "Pinocchio-original-art.png", "struwwelpeter": "Struwwelpeter-original-art.png", "the-war-of-the-worlds": "The-War-of-the-Worlds-original-art.png", "the-invisible-man": "The-Invisible-Man-original-art.png", "the-island-of-doctor-moreau": "The-Island-of-Doctor-Moreau-original-art.png", "twenty-thousand-leagues-under-the-sea": "Twenty-Thousand-Leagues-Under-the-Sea-original-art.png", "flatland": "Flatland-original-art.png", "second-variety-and-other-stories": "Second-Variety-and-Other-Stories-original-art.png", "war-and-peace": "War-and-Peace-original-art.png", "gulliver-s-travels": "Gulliver-s-Travels-original-art.png", "les-mis-rables": "Les-Miserables-original-art.png", "the-scarlet-letter": "The-Scarlet-Letter-original-art.png", "heidi": "Heidi-original-art.png", "anne-of-green-gables": "Anne-of-Green-Gables-original-art.png", "jane-eyre": "Jane-Eyre-original-art.png", "robinson-crusoe": "Robinson-Crusoe-original-art.png", "the-jungle-book": "The-Jungle-Book-original-art.png", "the-autobiography-of-benjamin-franklin": "The-Autobiography-of-Benjamin-Franklin-original-art.png", "the-science-of-getting-rich": "The-Science-of-Getting-Rich-original-art.png", "the-art-of-war": "The-Art-of-War-original-art.png", "the-prince": "The-Prince-original-art.png", "the-art-of-public-speaking": "The-Art-of-Public-Speaking-original-art.png", "the-interpretation-of-dreams": "The-Interpretation-of-Dreams-original-art.png", "the-crowd": "The-Crowd-original-art.png", "the-odyssey": "The-Odyssey-original-art.png", "the-voyage-of-the-beagle": "The-Voyage-of-the-Beagle-original-art.png", "the-arabian-nights": "The-Arabian-Nights-original-art.png", "the-hound-of-the-baskervilles": "The-Hound-of-the-Baskervilles-original-art.png", "the-velveteen-rabbit": "The-Velveteen-Rabbit-original-art.png", "the-diary-of-samuel-pepys": "The-Diary-of-Samuel-Pepys-original-art.png", "little-women": "Little-Women-original-art.png", "the-call-of-the-wild": "The-Call-of-the-Wild-original-art.png", "persuasion": "Persuasion-original-art.png", "three-men-in-a-boat": "Three-Men-in-a-Boat-original-art.png", "siddhartha": "Siddhartha-original-art.png", "the-legend-of-sleepy-hollow": "The-Legend-of-Sleepy-Hollow-original-art.png", "gitanjali": "Gitanjali-original-art.png", "the-compleat-angler": "The-Compleat-Angler-original-art.png", "cranford": "Cranford-original-art.png", "the-chemical-history-of-a-candle": "The-Chemical-History-of-a-Candle-original-art.png", "the-moonstone": "The-Moonstone-original-art.png", "the-histories": "The-Histories-original-art.png", "the-book-of-tea": "The-Book-of-Tea-original-art.png", "travels-with-a-donkey-in-the-cevennes": "Travels-with-a-Donkey-in-the-Cevennes-original-art.png", "black-beauty": "Black-Beauty-original-art.png", "kwaidan": "Kwaidan-original-art.png", "the-consolation-of-philosophy": "The-Consolation-of-Philosophy-original-art.png", "far-from-the-madding-crowd": "Far-from-the-Madding-Crowd-original-art.png", "the-natural-history-of-selborne": "The-Natural-History-of-Selborne-original-art.png", "just-so-stories": "Just-So-Stories-original-art.png", "the-rime-of-the-ancient-mariner": "The-Rime-of-the-Ancient-Mariner-original-art.png", "the-mysterious-affair-at-styles": "The-Mysterious-Affair-at-Styles-original-art.png", "the-kalevala": "The-Kalevala-original-art.png", "a-lady-s-life-in-the-rocky-mountains": "A-Lady-s-Life-in-the-Rocky-Mountains-original-art.png", "the-wonderful-adventures-of-nils": "The-Wonderful-Adventures-of-Nils-original-art.png", "the-chimes": "The-Chimes-original-art.png", "the-cricket-on-the-hearth": "The-Cricket-on-the-Hearth-original-art.png", "the-haunted-man-and-the-ghost-s-bargain": "The-Haunted-Man-and-the-Ghost-s-Bargain-original-art.png", "the-night-before-christmas-and-other-popular-stories-for-children": "The-Night-Before-Christmas-and-Other-Popular-Stories-for-Children-original-art.png", "the-gift-of-the-magi-and-other-stories": "The-Gift-of-the-Magi-and-Other-Stories-original-art.png", "the-life-and-adventures-of-santa-claus": "The-Life-and-Adventures-of-Santa-Claus-original-art.png", "the-story-of-the-other-wise-man": "The-Story-of-the-Other-Wise-Man-original-art.png", "christmas-stories": "Christmas-Stories-original-art.png", "ghost-stories-of-an-antiquary": "Ghost-Stories-of-an-Antiquary-original-art.png", "the-pilgrim-s-progress": "The-Pilgrim-s-Progress-original-art.png", "the-bhagavad-gita": "The-Bhagavad-Gita-original-art.png", "the-life-of-the-spider": "The-Life-of-the-Spider-original-art.png", "the-railway-children": "The-Railway-Children-original-art.png", "a-little-princess": "A-Little-Princess-original-art.png", "the-prophet": "The-Prophet-original-art.png", "the-innocence-of-father-brown": "The-Innocence-of-Father-Brown-original-art.png", "old-christmas": "Old-Christmas-original-art.png", "cape-cod": "Cape-Cod-original-art.png", "emma": "Emma-original-art.png", "the-woman-in-white": "The-Woman-in-White-original-art.png", "relativity-the-special-and-general-theory": "Relativity-The-Special-and-General-Theory-original-art.png"}
COVER_FILE = {"david-copperfield": "David-Copperfield-cover-with-words.jpg", "the-worst-journey-in-the-world": "The-Worst-Journey-in-the-World-cover-with-words.jpg", "the-celtic-twilight": "The-Celtic-Twilight-cover-with-words.jpg", "a-tale-of-two-cities": "A-Tale-of-Two-Cities-cover-with-words.jpg", "my-man-jeeves": "My-Man-Jeeves-cover-with-words.jpg", "the-blue-fairy-book": "The-Blue-Fairy-Book-cover-with-words.jpg", "the-poems-of-emily-dickinson": "The-Poems-of-Emily-Dickinson-cover-with-words.jpg", "the-iliad": "The-Iliad-cover-with-words.jpg", "the-elements-of-style": "The-Elements-of-Style-cover-with-words.jpg", "a-room-with-a-view": "A-Room-with-a-View-cover-with-words.jpg", "the-canterville-ghost": "The-Canterville-Ghost-cover-with-words.jpg", "south": "South-cover-with-words.jpg", "the-diary-of-a-nobody": "The-Diary-of-a-Nobody-cover-with-words.jpg", "the-enchanted-april": "The-Enchanted-April-cover-with-words.jpg", "aesop-s-fables": "Aesop-s-Fables-cover-with-words.jpg", "the-man-who-was-thursday": "The-Man-Who-Was-Thursday-cover-with-words.jpg", "spoon-river-anthology": "Spoon-River-Anthology-cover-with-words.jpg", "life-on-the-mississippi": "Life-on-the-Mississippi-cover-with-words.jpg", "the-lost-world": "The-Lost-World-cover-with-words.jpg", "on-the-origin-of-species": "On-the-Origin-of-Species-cover-with-words.jpg", "soards-guide-book-of-new-orleans": "Soards-Guide-Book-of-New-Orleans-cover-with-words.jpg", "the-times-picayune-guide-to-new-orleans": "The-Times-Picayune-Guide-to-New-Orleans-cover-with-words.jpg", "norman-s-new-orleans-and-environs": "Norman-s-New-Orleans-and-Environs-cover-with-words.jpg", "the-phantom-of-the-opera": "The-Phantom-of-the-Opera-cover-with-words.jpg", "the-federalist-papers": "The-Federalist-Papers-cover-with-words.jpg", "the-red-house-mystery": "The-Red-House-Mystery-cover-with-words.jpg", "a-child-s-garden-of-verses": "A-Child-s-Garden-of-Verses-cover-with-words.jpg", "sense-and-sensibility": "Sense-and-Sensibility-cover-with-words.jpg", "leaves-of-grass": "Leaves-of-Grass-cover-with-words.jpg", "the-story-of-doctor-dolittle": "The-Story-of-Doctor-Dolittle-cover-with-words.jpg", "pride-and-prejudice": "Pride-and-Prejudice-cover-with-words.jpg", "frankenstein": "Frankenstein-cover-with-words.jpg", "dracula": "Dracula-cover-with-words.jpg", "moby-dick": "Moby-Dick-cover-with-words.jpg", "the-strange-case-of-dr-jekyll-and-mr-hyde": "The-Strange-Case-of-Dr-Jekyll-and-Mr-Hyde-cover-with-words.jpg", "walden": "Walden-cover-with-words.jpg", "wuthering-heights": "Wuthering-Heights-cover-with-words.jpg", "peter-pan": "Peter-Pan-cover-with-words.jpg", "great-expectations": "Great-Expectations-cover-with-words.jpg", "the-picture-of-dorian-gray": "The-Picture-of-Dorian-Gray-cover-with-words.jpg", "the-wonderful-wizard-of-oz": "The-Wonderful-Wizard-of-Oz-cover-with-words.jpg", "carmilla": "Carmilla-cover-with-words.jpg", "the-time-machine": "The-Time-Machine-cover-with-words.jpg", "alice-s-adventures-in-wonderland": "Alices-Adventures-in-Wonderland-cover-with-words.jpg", "the-wind-in-the-willows": "The-Wind-in-the-Willows-cover-with-words.jpg", "the-secret-garden": "The-Secret-Garden-cover-with-words.jpg", "grimms-fairy-tales": "Grimms-Fairy-Tales-cover-with-words.jpg", "the-adventures-of-sherlock-holmes": "The-Adventures-of-Sherlock-Holmes-cover-with-words.jpg", "a-christmas-carol": "A-Christmas-Carol-cover-with-words.jpg", "treasure-island": "Treasure-Island-cover-with-words.jpg", "the-great-gatsby": "The-Great-Gatsby-cover-with-words.jpg", "winnie-the-pooh": "Winnie-the-Pooh-cover-with-words.jpg", "tarzan-of-the-apes": "Tarzan-of-the-Apes-cover-with-words.jpg", "the-adventures-of-tom-sawyer": "The-Adventures-of-Tom-Sawyer-cover-with-words.jpg", "adventures-of-huckleberry-finn": "Adventures-of-Huckleberry-Finn-cover-with-words.jpg", "meditations": "Meditations-cover-with-words.jpg", "don-quixote": "Don-Quixote-cover-with-words.jpg", "around-the-world-in-80-days": "Around-the-World-in-80-Days-cover-with-words.jpg", "the-count-of-monte-cristo": "The-Count-of-Monte-Cristo-cover-with-words.jpg", "crime-and-punishment": "Crime-and-Punishment-cover-with-words.jpg", "through-the-looking-glass": "Through-the-Looking-Glass-cover-with-words.jpg", "pinocchio": "Pinocchio-cover-with-words.jpg", "struwwelpeter": "Struwwelpeter-cover-with-words.jpg", "the-war-of-the-worlds": "The-War-of-the-Worlds-cover-with-words.jpg", "the-invisible-man": "The-Invisible-Man-cover-with-words.jpg", "the-island-of-doctor-moreau": "The-Island-of-Doctor-Moreau-cover-with-words.jpg", "twenty-thousand-leagues-under-the-sea": "Twenty-Thousand-Leagues-Under-the-Sea-cover-with-words.jpg", "flatland": "Flatland-cover-with-words.jpg", "second-variety-and-other-stories": "Second-Variety-and-Other-Stories-cover-with-words.jpg", "war-and-peace": "War-and-Peace-cover-with-words.jpg", "gulliver-s-travels": "Gulliver-s-Travels-cover-with-words.jpg", "les-mis-rables": "Les-Miserables-cover-with-words.jpg", "the-scarlet-letter": "The-Scarlet-Letter-cover-with-words.jpg", "heidi": "Heidi-cover-with-words.jpg", "anne-of-green-gables": "Anne-of-Green-Gables-cover-with-words.jpg", "jane-eyre": "Jane-Eyre-cover-with-words.jpg", "robinson-crusoe": "Robinson-Crusoe-cover-with-words.jpg", "the-jungle-book": "The-Jungle-Book-cover-with-words.jpg", "the-autobiography-of-benjamin-franklin": "The-Autobiography-of-Benjamin-Franklin-cover-with-words.jpg", "the-science-of-getting-rich": "The-Science-of-Getting-Rich-cover-with-words.jpg", "the-art-of-war": "The-Art-of-War-cover-with-words.jpg", "the-prince": "The-Prince-cover-with-words.jpg", "the-art-of-public-speaking": "The-Art-of-Public-Speaking-cover-with-words.jpg", "the-interpretation-of-dreams": "The-Interpretation-of-Dreams-cover-with-words.jpg", "the-crowd": "The-Crowd-cover-with-words.jpg", "the-odyssey": "The-Odyssey-cover-with-words.jpg", "the-voyage-of-the-beagle": "The-Voyage-of-the-Beagle-cover-with-words.jpg", "the-arabian-nights": "The-Arabian-Nights-cover-with-words.jpg", "the-hound-of-the-baskervilles": "The-Hound-of-the-Baskervilles-cover-with-words.jpg", "the-velveteen-rabbit": "The-Velveteen-Rabbit-cover-with-words.jpg", "the-diary-of-samuel-pepys": "The-Diary-of-Samuel-Pepys-cover-with-words.jpg", "little-women": "Little-Women-cover-with-words.jpg", "the-call-of-the-wild": "The-Call-of-the-Wild-cover-with-words.jpg", "persuasion": "Persuasion-cover-with-words.jpg", "three-men-in-a-boat": "Three-Men-in-a-Boat-cover-with-words.jpg", "siddhartha": "Siddhartha-cover-with-words.jpg", "the-legend-of-sleepy-hollow": "The-Legend-of-Sleepy-Hollow-cover-with-words.jpg", "gitanjali": "Gitanjali-cover-with-words.jpg", "the-compleat-angler": "The-Compleat-Angler-cover-with-words.jpg", "cranford": "Cranford-cover-with-words.jpg", "the-chemical-history-of-a-candle": "The-Chemical-History-of-a-Candle-cover-with-words.jpg", "the-moonstone": "The-Moonstone-cover-with-words.jpg", "the-histories": "The-Histories-cover-with-words.jpg", "the-book-of-tea": "The-Book-of-Tea-cover-with-words.jpg", "travels-with-a-donkey-in-the-cevennes": "Travels-with-a-Donkey-in-the-Cevennes-cover-with-words.jpg", "black-beauty": "Black-Beauty-cover-with-words.jpg", "kwaidan": "Kwaidan-cover-with-words.jpg", "the-consolation-of-philosophy": "The-Consolation-of-Philosophy-cover-with-words.jpg", "far-from-the-madding-crowd": "Far-from-the-Madding-Crowd-cover-with-words.jpg", "the-natural-history-of-selborne": "The-Natural-History-of-Selborne-cover-with-words.jpg", "just-so-stories": "Just-So-Stories-cover-with-words.jpg", "the-rime-of-the-ancient-mariner": "The-Rime-of-the-Ancient-Mariner-cover-with-words.jpg", "the-mysterious-affair-at-styles": "The-Mysterious-Affair-at-Styles-cover-with-words.jpg", "the-kalevala": "The-Kalevala-cover-with-words.jpg", "a-lady-s-life-in-the-rocky-mountains": "A-Lady-s-Life-in-the-Rocky-Mountains-cover-with-words.jpg", "the-wonderful-adventures-of-nils": "The-Wonderful-Adventures-of-Nils-cover-with-words.jpg", "the-chimes": "The-Chimes-cover-with-words.jpg", "the-cricket-on-the-hearth": "The-Cricket-on-the-Hearth-cover-with-words.jpg", "the-haunted-man-and-the-ghost-s-bargain": "The-Haunted-Man-and-the-Ghost-s-Bargain-cover-with-words.jpg", "the-night-before-christmas-and-other-popular-stories-for-children": "The-Night-Before-Christmas-and-Other-Popular-Stories-for-Children-cover-with-words.jpg", "the-gift-of-the-magi-and-other-stories": "The-Gift-of-the-Magi-and-Other-Stories-cover-with-words.jpg", "the-life-and-adventures-of-santa-claus": "The-Life-and-Adventures-of-Santa-Claus-cover-with-words.jpg", "the-story-of-the-other-wise-man": "The-Story-of-the-Other-Wise-Man-cover-with-words.jpg", "christmas-stories": "Christmas-Stories-cover-with-words.jpg", "ghost-stories-of-an-antiquary": "Ghost-Stories-of-an-Antiquary-cover-with-words.jpg", "the-pilgrim-s-progress": "The-Pilgrim-s-Progress-cover-with-words.jpg", "the-bhagavad-gita": "The-Bhagavad-Gita-cover-with-words.jpg", "the-life-of-the-spider": "The-Life-of-the-Spider-cover-with-words.jpg", "the-railway-children": "The-Railway-Children-cover-with-words.jpg", "a-little-princess": "A-Little-Princess-cover-with-words.jpg", "the-prophet": "The-Prophet-cover-with-words.jpg", "the-innocence-of-father-brown": "The-Innocence-of-Father-Brown-cover-with-words.jpg", "old-christmas": "Old-Christmas-cover-with-words.jpg", "cape-cod": "Cape-Cod-cover-with-words.jpg", "emma": "Emma-cover-with-words.jpg", "the-woman-in-white": "The-Woman-in-White-cover-with-words.jpg", "relativity-the-special-and-general-theory": "Relativity-The-Special-and-General-Theory-cover-with-words.jpg"}
COVER_SLUG = {"david-copperfield-cover.jpg": "david-copperfield", "worst-journey-cover.jpg": "the-worst-journey-in-the-world", "celtic-twilight-cover.jpg": "the-celtic-twilight", "tale-of-two-cities-cover.jpg": "a-tale-of-two-cities", "my-man-jeeves-cover.jpg": "my-man-jeeves", "blue-fairy-book-cover.jpg": "the-blue-fairy-book", "emily-dickinson-cover.jpg": "the-poems-of-emily-dickinson", "iliad-cover.jpg": "the-iliad", "elements-of-style-cover.jpg": "the-elements-of-style", "room-with-a-view-cover.jpg": "a-room-with-a-view", "canterville-ghost-cover.jpg": "the-canterville-ghost", "south-cover.jpg": "south", "diary-of-a-nobody-cover.jpg": "the-diary-of-a-nobody", "enchanted-april-cover.jpg": "the-enchanted-april", "aesop-cover.jpg": "aesop-s-fables", "thursday-cover.jpg": "the-man-who-was-thursday", "spoon-river-cover.jpg": "spoon-river-anthology", "mississippi-cover.jpg": "life-on-the-mississippi", "lost-world-cover.jpg": "the-lost-world", "origin-of-species-cover.jpg": "on-the-origin-of-species", "soards-guide-cover.jpg": "soards-guide-book-of-new-orleans", "times-picayune-guide-cover.jpg": "the-times-picayune-guide-to-new-orleans", "norman-new-orleans-cover.jpg": "norman-s-new-orleans-and-environs", "phantom-opera-cover.jpg": "the-phantom-of-the-opera", "federalist-papers-cover.jpg": "the-federalist-papers", "red-house-mystery-cover.jpg": "the-red-house-mystery", "child-s-garden-cover.jpg": "a-child-s-garden-of-verses", "sense-and-sensibility-cover.jpg": "sense-and-sensibility", "leaves-of-grass-cover.jpg": "leaves-of-grass", "doctor-dolittle-cover.jpg": "the-story-of-doctor-dolittle", "pride-and-prejudice-cover.jpg": "pride-and-prejudice", "frankenstein-cover.jpg": "frankenstein", "dracula-cover.jpg": "dracula", "moby-dick-cover.jpg": "moby-dick", "jekyll-and-hyde-cover.jpg": "the-strange-case-of-dr-jekyll-and-mr-hyde", "walden-cover.jpg": "walden", "wuthering-heights-cover.jpg": "wuthering-heights", "peter-pan-cover.jpg": "peter-pan", "great-expectations-cover.jpg": "great-expectations", "dorian-gray-cover.jpg": "the-picture-of-dorian-gray", "wizard-of-oz-cover.jpg": "the-wonderful-wizard-of-oz", "carmilla-cover.jpg": "carmilla", "the-time-machine-cover.jpg": "the-time-machine", "alice-in-wonderland-cover.jpg": "alice-s-adventures-in-wonderland", "wind-in-the-willows-cover.jpg": "the-wind-in-the-willows", "secret-garden-cover.jpg": "the-secret-garden", "grimms-fairy-tales-cover.jpg": "grimms-fairy-tales", "sherlock-holmes-cover.jpg": "the-adventures-of-sherlock-holmes", "christmas-carol-cover.jpg": "a-christmas-carol", "treasure-island-cover.jpg": "treasure-island", "great-gatsby-cover.jpg": "the-great-gatsby", "winnie-the-pooh-cover.jpg": "winnie-the-pooh", "tarzan-of-the-apes-cover.jpg": "tarzan-of-the-apes", "tom-sawyer-cover.jpg": "the-adventures-of-tom-sawyer", "huckleberry-finn-cover.jpg": "adventures-of-huckleberry-finn", "meditations-cover.jpg": "meditations", "don-quixote-cover.jpg": "don-quixote", "around-the-world-in-80-days-cover.jpg": "around-the-world-in-80-days", "count-of-monte-cristo-cover.jpg": "the-count-of-monte-cristo", "crime-and-punishment-cover.jpg": "crime-and-punishment", "through-the-looking-glass-cover.jpg": "through-the-looking-glass", "pinocchio-cover.jpg": "pinocchio", "struwwelpeter-cover.jpg": "struwwelpeter", "the-war-of-the-worlds-cover.jpg": "the-war-of-the-worlds", "the-invisible-man-cover.jpg": "the-invisible-man", "the-island-of-doctor-moreau-cover.jpg": "the-island-of-doctor-moreau", "twenty-thousand-leagues-cover.jpg": "twenty-thousand-leagues-under-the-sea", "flatland-cover.jpg": "flatland", "second-variety-cover.jpg": "second-variety-and-other-stories", "war-and-peace-cover.jpg": "war-and-peace", "gullivers-travels-cover.jpg": "gulliver-s-travels", "les-miserables-cover.jpg": "les-mis-rables", "the-scarlet-letter-cover.jpg": "the-scarlet-letter", "heidi-cover.jpg": "heidi", "anne-of-green-gables-cover.jpg": "anne-of-green-gables", "jane-eyre-cover.jpg": "jane-eyre", "robinson-crusoe-cover.jpg": "robinson-crusoe", "the-jungle-book-cover.jpg": "the-jungle-book", "the-autobiography-of-benjamin-franklin-cover.jpg": "the-autobiography-of-benjamin-franklin", "the-science-of-getting-rich-cover.jpg": "the-science-of-getting-rich", "the-art-of-war-cover.jpg": "the-art-of-war", "the-prince-cover.jpg": "the-prince", "the-art-of-public-speaking-cover.jpg": "the-art-of-public-speaking", "the-interpretation-of-dreams-cover.jpg": "the-interpretation-of-dreams", "the-crowd-cover.jpg": "the-crowd", "the-odyssey-cover.jpg": "the-odyssey", "the-voyage-of-the-beagle-cover.jpg": "the-voyage-of-the-beagle", "the-arabian-nights-cover.jpg": "the-arabian-nights", "the-hound-of-the-baskervilles-cover.jpg": "the-hound-of-the-baskervilles", "the-velveteen-rabbit-cover.jpg": "the-velveteen-rabbit", "the-diary-of-samuel-pepys-cover.jpg": "the-diary-of-samuel-pepys", "little-women-cover.jpg": "little-women", "the-call-of-the-wild-cover.jpg": "the-call-of-the-wild", "persuasion-cover.jpg": "persuasion", "three-men-in-a-boat-cover.jpg": "three-men-in-a-boat", "siddhartha-cover.jpg": "siddhartha", "sleepy-hollow-cover.jpg": "the-legend-of-sleepy-hollow", "gitanjali-cover.jpg": "gitanjali", "compleat-angler-cover.jpg": "the-compleat-angler", "cranford-cover.jpg": "cranford", "candle-cover.jpg": "the-chemical-history-of-a-candle", "moonstone-cover.jpg": "the-moonstone", "histories-cover.jpg": "the-histories", "book-of-tea-cover.jpg": "the-book-of-tea", "travels-with-a-donkey-cover.jpg": "travels-with-a-donkey-in-the-cevennes", "black-beauty-cover.jpg": "black-beauty", "kwaidan-cover.jpg": "kwaidan", "consolation-cover.jpg": "the-consolation-of-philosophy", "madding-cover.jpg": "far-from-the-madding-crowd", "selborne-cover.jpg": "the-natural-history-of-selborne", "just-so-cover.jpg": "just-so-stories", "ancient-mariner-cover.jpg": "the-rime-of-the-ancient-mariner", "styles-cover.jpg": "the-mysterious-affair-at-styles", "kalevala-cover.jpg": "the-kalevala", "rocky-mountains-cover.jpg": "a-lady-s-life-in-the-rocky-mountains", "nils-cover.jpg": "the-wonderful-adventures-of-nils", "chimes-cover.jpg": "the-chimes", "cricket-cover.jpg": "the-cricket-on-the-hearth", "haunted-man-cover.jpg": "the-haunted-man-and-the-ghost-s-bargain", "night-before-christmas-cover.jpg": "the-night-before-christmas-and-other-popular-stories-for-children", "gift-of-the-magi-cover.jpg": "the-gift-of-the-magi-and-other-stories", "santa-claus-cover.jpg": "the-life-and-adventures-of-santa-claus", "other-wise-man-cover.jpg": "the-story-of-the-other-wise-man", "christmas-stories-cover.jpg": "christmas-stories", "ghost-stories-antiquary-cover.jpg": "ghost-stories-of-an-antiquary", "pilgrims-progress-cover.jpg": "the-pilgrim-s-progress", "bhagavad-gita-cover.jpg": "the-bhagavad-gita", "life-of-the-spider-cover.jpg": "the-life-of-the-spider", "railway-children-cover.jpg": "the-railway-children", "little-princess-cover.jpg": "a-little-princess", "prophet-cover.jpg": "the-prophet", "father-brown-cover.jpg": "the-innocence-of-father-brown", "old-christmas-cover.jpg": "old-christmas", "cape-cod-cover.jpg": "cape-cod", "emma-cover.jpg": "emma", "woman-in-white-cover.jpg": "the-woman-in-white", "relativity-cover.jpg": "relativity-the-special-and-general-theory"}
ART_SLUG = {"copperfield": "david-copperfield", "worst": "the-worst-journey-in-the-world", "celtic": "the-celtic-twilight", "twocities": "a-tale-of-two-cities", "jeeves": "my-man-jeeves", "bluefairy": "the-blue-fairy-book", "dickinson": "the-poems-of-emily-dickinson", "iliad": "the-iliad", "style": "the-elements-of-style", "roomview": "a-room-with-a-view", "canterville": "the-canterville-ghost", "south": "south", "nobody": "the-diary-of-a-nobody", "april": "the-enchanted-april", "aesop": "aesop-s-fables", "thursday": "the-man-who-was-thursday", "spoon": "spoon-river-anthology", "mississippi": "life-on-the-mississippi", "lostworld": "the-lost-world", "origin": "on-the-origin-of-species", "soards": "soards-guide-book-of-new-orleans", "timespicayune": "the-times-picayune-guide-to-new-orleans", "norman": "norman-s-new-orleans-and-environs", "phantom": "the-phantom-of-the-opera", "federalist": "the-federalist-papers", "redhouse": "the-red-house-mystery", "versegarden": "a-child-s-garden-of-verses", "sense": "sense-and-sensibility", "leaves": "leaves-of-grass", "dolittle": "the-story-of-doctor-dolittle", "frankenstein": "frankenstein", "alice": "alice-s-adventures-in-wonderland", "carmilla": "carmilla", "carol": "a-christmas-carol", "crime": "crime-and-punishment", "dorian": "the-picture-of-dorian-gray", "dracula": "dracula", "eighty": "around-the-world-in-80-days", "garden": "the-secret-garden", "gatsby": "the-great-gatsby", "great": "great-expectations", "grimm": "grimms-fairy-tales", "huck": "adventures-of-huckleberry-finn", "hyde": "the-strange-case-of-dr-jekyll-and-mr-hyde", "meditations": "meditations", "moby": "moby-dick", "monte": "the-count-of-monte-cristo", "oz": "the-wonderful-wizard-of-oz", "peter": "peter-pan", "pooh": "winnie-the-pooh", "pride": "pride-and-prejudice", "quixote": "don-quixote", "sherlock": "the-adventures-of-sherlock-holmes", "tarzan": "tarzan-of-the-apes", "time": "the-time-machine", "tom": "the-adventures-of-tom-sawyer", "treasure": "treasure-island", "walden": "walden", "wind": "the-wind-in-the-willows", "looking": "through-the-looking-glass", "pinocchio": "pinocchio", "struwwelpeter": "struwwelpeter", "warworlds": "the-war-of-the-worlds", "invisible": "the-invisible-man", "moreau": "the-island-of-doctor-moreau", "leagues": "twenty-thousand-leagues-under-the-sea", "flatland": "flatland", "pkd": "second-variety-and-other-stories", "wuthering": "wuthering-heights", "warpeace": "war-and-peace", "gulliver": "gulliver-s-travels", "lesmis": "les-mis-rables", "scarlet": "the-scarlet-letter", "heidi": "heidi", "anne": "anne-of-green-gables", "janeeyre": "jane-eyre", "crusoe": "robinson-crusoe", "jungle": "the-jungle-book", "franklin": "the-autobiography-of-benjamin-franklin", "wealth": "the-science-of-getting-rich", "artofwar": "the-art-of-war", "prince": "the-prince", "speaking": "the-art-of-public-speaking", "dreams": "the-interpretation-of-dreams", "crowd": "the-crowd", "odyssey": "the-odyssey", "beagle": "the-voyage-of-the-beagle", "arabian": "the-arabian-nights", "hound": "the-hound-of-the-baskervilles", "velveteen": "the-velveteen-rabbit", "pepys": "the-diary-of-samuel-pepys", "littlewomen": "little-women", "callwild": "the-call-of-the-wild", "persuasion": "persuasion", "threemen": "three-men-in-a-boat", "siddhartha": "siddhartha", "sleepy": "the-legend-of-sleepy-hollow", "gitanjali": "gitanjali", "angler": "the-compleat-angler", "cranford": "cranford", "candle": "the-chemical-history-of-a-candle", "moonstone": "the-moonstone", "histories": "the-histories", "tea": "the-book-of-tea", "donkey": "travels-with-a-donkey-in-the-cevennes", "beauty": "black-beauty", "kwaidan": "kwaidan", "consolation": "the-consolation-of-philosophy", "madding": "far-from-the-madding-crowd", "selborne": "the-natural-history-of-selborne", "justso": "just-so-stories", "mariner": "the-rime-of-the-ancient-mariner", "styles": "the-mysterious-affair-at-styles", "kalevala": "the-kalevala", "rockies": "a-lady-s-life-in-the-rocky-mountains", "nils": "the-wonderful-adventures-of-nils", "chimes": "the-chimes", "cricket": "the-cricket-on-the-hearth", "haunted": "the-haunted-man-and-the-ghost-s-bargain", "nightbefore": "the-night-before-christmas-and-other-popular-stories-for-children", "magi": "the-gift-of-the-magi-and-other-stories", "santa": "the-life-and-adventures-of-santa-claus", "wiseman": "the-story-of-the-other-wise-man", "xmasstories": "christmas-stories", "ghost": "ghost-stories-of-an-antiquary", "pilgrim": "the-pilgrim-s-progress", "gita": "the-bhagavad-gita", "spider": "the-life-of-the-spider", "railway": "the-railway-children", "princess": "a-little-princess", "prophet": "the-prophet", "fatherbrown": "the-innocence-of-father-brown", "oldxmas": "old-christmas", "capecod": "cape-cod", "emma": "emma", "whitewoman": "the-woman-in-white", "relativity": "relativity-the-special-and-general-theory"}
BOOKS_DIR = ROOT / 'books'
FONT = next(iter(glob.glob('/usr/share/fonts/**/LiberationSerif-Regular.ttf', recursive=True) +
                 glob.glob('/usr/share/fonts/**/FreeSerif.ttf', recursive=True)))
CREAM = (244, 235, 214)
W, H = 1024, 1536

COVERS = [
    dict(art='copperfield.png', out='david-copperfield-cover.jpg', top=['DAVID', 'COPPERFIELD'], small=None, author='CHARLES DICKENS'),
    dict(art='worst.png', out='worst-journey-cover.jpg', top=['THE WORST JOURNEY', 'IN THE WORLD'], small=None, author='APSLEY CHERRY-GARRARD'),
    dict(art='celtic.png', out='celtic-twilight-cover.jpg', top=['THE CELTIC', 'TWILIGHT'], small=None, author='W. B. YEATS'),
    dict(art='twocities.png', out='tale-of-two-cities-cover.jpg', top=['A TALE OF', 'TWO CITIES'], small=None, author='CHARLES DICKENS'),
    dict(art='jeeves.png', out='my-man-jeeves-cover.jpg', top=['MY MAN', 'JEEVES'], small=None, author='P. G. WODEHOUSE'),
    dict(art='bluefairy.png', out='blue-fairy-book-cover.jpg', top=['THE BLUE', 'FAIRY BOOK'], small=None, author='ANDREW LANG'),
    dict(art='dickinson.png', out='emily-dickinson-cover.jpg', top=['THE POEMS OF', 'EMILY DICKINSON'], small=None, author='EMILY DICKINSON'),
    dict(art='iliad.png', out='iliad-cover.jpg', top=['THE ILIAD'], small=None, author='HOMER'),
    dict(art='style.png', out='elements-of-style-cover.jpg', top=['THE ELEMENTS', 'OF STYLE'], small=None, author='WILLIAM STRUNK JR.'),
    dict(art='roomview.png', out='room-with-a-view-cover.jpg', top=['A ROOM', 'WITH A VIEW'], small=None, author='E. M. FORSTER'),
    dict(art='canterville.png', out='canterville-ghost-cover.jpg', top=['THE CANTERVILLE', 'GHOST'], small=None, author='OSCAR WILDE'),
    dict(art='south.png', out='south-cover.jpg', top=['SOUTH!'], small=None, author='SIR ERNEST SHACKLETON'),
    dict(art='nobody.png', out='diary-of-a-nobody-cover.jpg', top=['THE DIARY', 'OF A NOBODY'], small=None, author='GEORGE AND WEEDON GROSSMITH'),
    dict(art='april.png', out='enchanted-april-cover.jpg', top=['THE ENCHANTED', 'APRIL'], small=None, author='ELIZABETH VON ARNIM'),
    dict(art='aesop.png', out='aesop-cover.jpg', top=["AESOP'S", 'FABLES'], small=None, author='AESOP'),
    dict(art='thursday.png', out='thursday-cover.jpg', top=['THE MAN WHO', 'WAS THURSDAY'], small=None, author='G. K. CHESTERTON'),
    dict(art='spoon.png', out='spoon-river-cover.jpg', top=['SPOON RIVER', 'ANTHOLOGY'], small=None, author='EDGAR LEE MASTERS'),
    dict(art='mississippi.png', out='mississippi-cover.jpg', top=['LIFE ON THE', 'MISSISSIPPI'], small=None, author='MARK TWAIN'),
    dict(art='lostworld.png', out='lost-world-cover.jpg', top=['THE LOST', 'WORLD'], small=None, author='SIR ARTHUR CONAN DOYLE'),
    dict(art='origin.png', out='origin-of-species-cover.jpg', top=['ON THE ORIGIN', 'OF SPECIES'], small=None, author='CHARLES DARWIN'),
    dict(art='phantom.png', out='phantom-opera-cover.jpg', top=['THE PHANTOM', 'OF THE OPERA'], small=None, author='GASTON LEROUX'),
    dict(art='federalist.png', out='federalist-papers-cover.jpg', top=['THE FEDERALIST', 'PAPERS'], small=None, author='HAMILTON, MADISON AND JAY'),
    dict(art='norman.png', out='norman-new-orleans-cover.jpg', top=["NORMAN'S", 'NEW ORLEANS'], small=None, below='AND ENVIRONS', author='B. M. NORMAN'),
    dict(art='timespicayune.png', out='times-picayune-guide-cover.jpg', top=['THE TIMES-', 'PICAYUNE GUIDE'], small=None, below='TO NEW ORLEANS', author='THE TIMES-PICAYUNE'),
    dict(art='soards.png', out='soards-guide-cover.jpg', top=["SOARDS'", 'GUIDE BOOK'], small=None, below='OF NEW ORLEANS', author='L. SOARDS'),
    dict(art='redhouse.png', out='red-house-mystery-cover.jpg', top=['THE RED HOUSE', 'MYSTERY'], small=None, author='A. A. MILNE'),
    dict(art='versegarden.png', out='child-s-garden-cover.jpg', top=['A CHILD\'S GARDEN', 'OF VERSES'], small=None, author='ROBERT LOUIS STEVENSON'),
    dict(art='sense.png', out='sense-and-sensibility-cover.jpg', top=['SENSE AND', 'SENSIBILITY'], small=None, author='JANE AUSTEN'),
    dict(art='leaves.png', out='leaves-of-grass-cover.jpg', top=['LEAVES', 'OF GRASS'], small=None, author='WALT WHITMAN'),
    dict(art='dolittle.png', out='doctor-dolittle-cover.jpg', top=['DOCTOR', 'DOLITTLE'], small='THE STORY OF', author='HUGH LOFTING'),
    dict(art='emma.png', out='emma-cover.jpg', top=['EMMA'], small=None, author='JANE AUSTEN'),
    dict(art='whitewoman.png', out='woman-in-white-cover.jpg', top=['THE WOMAN', 'IN WHITE'], small=None, author='WILKIE COLLINS'),
    dict(art='relativity.png', out='relativity-cover.jpg', top=['RELATIVITY'], small=None, below='THE SPECIAL AND GENERAL THEORY', author='ALBERT EINSTEIN'),
    dict(art='princess.png', out='little-princess-cover.jpg', top=['A LITTLE', 'PRINCESS'], small=None, author='FRANCES HODGSON BURNETT'),
    dict(art='prophet.png', out='prophet-cover.jpg', top=['THE PROPHET'], small=None, author='KAHLIL GIBRAN'),
    dict(art='fatherbrown.png', out='father-brown-cover.jpg', top=['FATHER BROWN'], small='THE INNOCENCE OF', author='G. K. CHESTERTON'),
    dict(art='oldxmas.png', out='old-christmas-cover.jpg', top=['OLD', 'CHRISTMAS'], small=None, author='WASHINGTON IRVING'),
    dict(art='capecod.png', out='cape-cod-cover.jpg', top=['CAPE COD'], small=None, author='HENRY DAVID THOREAU'),
    dict(art='ghost.png', out='ghost-stories-antiquary-cover.jpg', top=['GHOST STORIES', 'OF AN ANTIQUARY'], small=None, author='M. R. JAMES'),
    dict(art='pilgrim.png', out='pilgrims-progress-cover.jpg', top=['THE PILGRIM\'S', 'PROGRESS'], small=None, author='JOHN BUNYAN'),
    dict(art='gita.png', out='bhagavad-gita-cover.jpg', top=['THE BHAGAVAD', 'GITA'], small=None, below='THE SONG CELESTIAL', author='VYASA'),
    dict(art='spider.png', out='life-of-the-spider-cover.jpg', top=['THE SPIDER'], small='THE LIFE OF', author='J. HENRI FABRE'),
    dict(art='railway.png', out='railway-children-cover.jpg', top=['THE RAILWAY', 'CHILDREN'], small=None, author='E. NESBIT'),
    dict(art='chimes.png', out='chimes-cover.jpg', top=['THE CHIMES'], small=None, author='CHARLES DICKENS'),
    dict(art='cricket.png', out='cricket-cover.jpg', top=['THE CRICKET', 'ON THE HEARTH'], small=None, author='CHARLES DICKENS'),
    dict(art='haunted.png', out='haunted-man-cover.jpg', top=['THE HAUNTED', 'MAN'], small=None, below="AND THE GHOST'S BARGAIN", author='CHARLES DICKENS'),
    dict(art='nightbefore.png', out='night-before-christmas-cover.jpg', top=['THE NIGHT BEFORE', 'CHRISTMAS'], small=None, below='AND OTHER STORIES FOR CHILDREN', author='CLEMENT C. MOORE AND OTHERS'),
    dict(art='magi.png', out='gift-of-the-magi-cover.jpg', top=['THE GIFT OF', 'THE MAGI'], small=None, below='AND OTHER STORIES', author='O. HENRY'),
    dict(art='santa.png', out='santa-claus-cover.jpg', top=['SANTA CLAUS'], small='THE LIFE AND ADVENTURES OF', author='L. FRANK BAUM'),
    dict(art='wiseman.png', out='other-wise-man-cover.jpg', top=['THE OTHER', 'WISE MAN'], small='THE STORY OF', author='HENRY VAN DYKE'),
    dict(art='xmasstories.png', out='christmas-stories-cover.jpg', top=['CHRISTMAS', 'STORIES'], small=None, author='CHARLES DICKENS'),
    dict(art='mariner.png', out='ancient-mariner-cover.jpg', top=['THE RIME OF THE','ANCIENT MARINER'], small=None, author='SAMUEL TAYLOR COLERIDGE'),
    dict(art='styles.png', out='styles-cover.jpg', top=['THE MYSTERIOUS','AFFAIR AT STYLES'], small=None, author='AGATHA CHRISTIE'),
    dict(art='kalevala.png', out='kalevala-cover.jpg', top=['THE KALEVALA'], small=None, author='ELIAS LÖNNROT'),
    dict(art='rockies.png', out='rocky-mountains-cover.jpg', top=["A LADY'S LIFE IN THE",'ROCKY MOUNTAINS'], small=None, author='ISABELLA L. BIRD'),
    dict(art='nils.png', out='nils-cover.jpg', top=['THE WONDERFUL','ADVENTURES OF NILS'], small=None, author='SELMA LAGERLÖF'),
    dict(art='kwaidan.png', out='kwaidan-cover.jpg', top=['KWAIDAN'], small=None, below='STORIES OF STRANGE THINGS', author='LAFCADIO HEARN'),
    dict(art='consolation.png', out='consolation-cover.jpg', top=['THE CONSOLATION', 'OF PHILOSOPHY'], small=None, author='BOETHIUS'),
    dict(art='madding.png', out='madding-cover.jpg', top=['FAR FROM THE', 'MADDING CROWD'], small=None, author='THOMAS HARDY'),
    dict(art='selborne.png', out='selborne-cover.jpg', top=['THE NATURAL', 'HISTORY'], small=None, below='OF SELBORNE', author='GILBERT WHITE'),
    dict(art='justso.png', out='just-so-cover.jpg', top=['JUST SO', 'STORIES'], small=None, author='RUDYARD KIPLING'),
    dict(art='moonstone.png', out='moonstone-cover.jpg', top=['THE MOONSTONE'], small=None, author='WILKIE COLLINS'),
    dict(art='histories.png', out='histories-cover.jpg', top=['THE HISTORIES'], small=None, author='HERODOTUS'),
    dict(art='tea.png', out='book-of-tea-cover.jpg', top=['THE BOOK', 'OF TEA'], small=None, author='KAKUZO OKAKURA'),
    dict(art='donkey.png', out='travels-with-a-donkey-cover.jpg', top=['TRAVELS WITH', 'A DONKEY'], small=None, below='IN THE CÉVENNES', author='ROBERT LOUIS STEVENSON'),
    dict(art='beauty.png', out='black-beauty-cover.jpg', top=['BLACK BEAUTY'], small=None, author='ANNA SEWELL'),
    dict(art='sleepy.png', out='sleepy-hollow-cover.jpg', top=['THE LEGEND OF', 'SLEEPY HOLLOW'], small=None, author='WASHINGTON IRVING'),
    dict(art='gitanjali.png', out='gitanjali-cover.jpg', top=['GITANJALI'], small=None, author='RABINDRANATH TAGORE'),
    dict(art='angler.png', out='compleat-angler-cover.jpg', top=['THE COMPLEAT', 'ANGLER'], small=None, author='IZAAK WALTON'),
    dict(art='cranford.png', out='cranford-cover.jpg', top=['CRANFORD'], small=None, author='ELIZABETH GASKELL'),
    dict(art='candle.png', out='candle-cover.jpg', top=['A CANDLE'], small='THE CHEMICAL HISTORY OF', author='MICHAEL FARADAY'),
    dict(art='littlewomen.png', out='little-women-cover.jpg', top=['LITTLE WOMEN'], small=None, author='LOUISA MAY ALCOTT'),
    dict(art='callwild.png', out='the-call-of-the-wild-cover.jpg', top=['THE CALL OF','THE WILD'], small=None, author='JACK LONDON'),
    dict(art='persuasion.png', out='persuasion-cover.jpg', top=['PERSUASION'], small=None, author='JANE AUSTEN'),
    dict(art='threemen.png', out='three-men-in-a-boat-cover.jpg', top=['THREE MEN','IN A BOAT'], small=None, author='JEROME K. JEROME'),
    dict(art='siddhartha.png', out='siddhartha-cover.jpg', top=['SIDDHARTHA'], small=None, author='HERMANN HESSE'),
    dict(art='beagle.png', out='the-voyage-of-the-beagle-cover.jpg', top=['THE VOYAGE OF','THE BEAGLE'], small=None, author='CHARLES DARWIN'),
    dict(art='arabian.png', out='the-arabian-nights-cover.jpg', top=['THE ARABIAN','NIGHTS'], small=None, author='ANDREW LANG'),
    dict(art='hound.png', out='the-hound-of-the-baskervilles-cover.jpg', top=['THE HOUND OF THE','BASKERVILLES'], small=None, author='ARTHUR CONAN DOYLE'),
    dict(art='velveteen.png', out='the-velveteen-rabbit-cover.jpg', top=['THE VELVETEEN','RABBIT'], small=None, author='MARGERY WILLIAMS'),
    dict(art='pepys.png', out='the-diary-of-samuel-pepys-cover.jpg', top=['THE DIARY OF','SAMUEL PEPYS'], small=None, author='SAMUEL PEPYS'),
    dict(art='odyssey.png', out='the-odyssey-cover.jpg', top=['THE ODYSSEY'], small=None, author='HOMER'),
    dict(art='pkd.png', out='second-variety-cover.jpg', top=['SECOND VARIETY','AND OTHER STORIES'], small=None, below='THIRTEEN EARLY STORIES', author='PHILIP K. DICK'),
    dict(art='warworlds.png', bottom=True, out='the-war-of-the-worlds-cover.jpg', top=['THE WAR OF','THE WORLDS'], small=None, author='H. G. WELLS'),
    dict(art='invisible.png', out='the-invisible-man-cover.jpg', top=['THE INVISIBLE','MAN'], small=None, author='H. G. WELLS'),
    dict(art='moreau.png', out='the-island-of-doctor-moreau-cover.jpg', top=['THE ISLAND OF','DOCTOR MOREAU'], small=None, author='H. G. WELLS'),
    dict(art='leagues.png', out='twenty-thousand-leagues-cover.jpg', top=['TWENTY THOUSAND','LEAGUES UNDER','THE SEA'], small=None, author='JULES VERNE'),
    dict(art='flatland.png', out='flatland-cover.jpg', top=['FLATLAND'], small=None, below='A ROMANCE OF MANY DIMENSIONS', author='EDWIN A. ABBOTT'),
    dict(art='looking.png', bottom=True, out='through-the-looking-glass-cover.jpg', top=['THROUGH THE','LOOKING-GLASS'], small=None, author='LEWIS CARROLL'),
    dict(art='pinocchio.png', out='pinocchio-cover.jpg', top=['PINOCCHIO'], small=None, author='CARLO COLLODI'),
    dict(art='struwwelpeter.png', out='struwwelpeter-cover.jpg', top=['STRUWWELPETER'], small=None, author='HEINRICH HOFFMANN'),
    dict(art='walden.png', out='walden-cover.jpg', top=['WALDEN'], small=None, below='OR, LIFE IN THE WOODS', author='HENRY DAVID THOREAU'),
    dict(art='dracula.png', out='dracula-cover.jpg', top=['DRACULA'], small=None, author='BRAM STOKER'),
    dict(art='pride.png', out='pride-and-prejudice-cover.jpg', top=['PRIDE AND', 'PREJUDICE'], small=None, author='JANE AUSTEN'),
    dict(art='moby.png', out='moby-dick-cover.jpg', top=['MOBY-DICK'], small=None, author='HERMAN MELVILLE'),
    dict(art='hyde.png', out='jekyll-and-hyde-cover.jpg', top=['DR JEKYLL', 'AND MR HYDE'], small='THE STRANGE CASE OF', author='ROBERT LOUIS STEVENSON'),
    dict(art='wuthering.png', out='wuthering-heights-cover.jpg', top=['WUTHERING','HEIGHTS'], small=None, author='EMILY BRONTË'),
    dict(art='peter.png', out='peter-pan-cover.jpg', top=['PETER PAN'], small=None, author='J. M. BARRIE'),
    dict(art='great.png', out='great-expectations-cover.jpg', top=['GREAT','EXPECTATIONS'], small=None, author='CHARLES DICKENS'),
    dict(art='dorian.png', out='dorian-gray-cover.jpg', top=['THE PICTURE OF','DORIAN GRAY'], small=None, author='OSCAR WILDE'),
    dict(art='oz.png', out='wizard-of-oz-cover.jpg', top=['THE WONDERFUL','WIZARD OF OZ'], small=None, bottom=True, author='L. FRANK BAUM'),
    dict(art='carmilla.png', out='carmilla-cover.jpg', top=['CARMILLA'], small=None, author='J. SHERIDAN LE FANU'),
    dict(art='time.png', out='the-time-machine-cover.jpg', top=['THE TIME','MACHINE'], small=None, bottom=True, author='H. G. WELLS'),
    dict(art='alice.png', bottom=True, out='alice-in-wonderland-cover.jpg', top=['ALICE’S ADVENTURES','IN WONDERLAND'], small=None, author='LEWIS CARROLL'),
    dict(art='wind.png', bottom=True, out='wind-in-the-willows-cover.jpg', top=['THE WIND IN','THE WILLOWS'], small=None, author='KENNETH GRAHAME'),
    dict(art='garden.png', bottom=True, out='secret-garden-cover.jpg', top=['THE SECRET','GARDEN'], small=None, author='FRANCES HODGSON BURNETT'),
    dict(art='grimm.png', bottom=True, out='grimms-fairy-tales-cover.jpg', top=['GRIMMS’','FAIRY TALES'], small=None, author='THE BROTHERS GRIMM'),
    dict(art='sherlock.png', bottom=True, out='sherlock-holmes-cover.jpg', top=['THE ADVENTURES OF','SHERLOCK HOLMES'], small=None, author='SIR ARTHUR CONAN DOYLE'),
    dict(art='carol.png', out='christmas-carol-cover.jpg', top=['A CHRISTMAS','CAROL'], small=None, author='CHARLES DICKENS'),
    dict(art='treasure.png', bottom=True, out='treasure-island-cover.jpg', top=['TREASURE','ISLAND'], small=None, author='ROBERT LOUIS STEVENSON'),
    dict(art='gatsby.png', bottom=True, out='great-gatsby-cover.jpg', top=['THE GREAT','GATSBY'], small=None, author='F. SCOTT FITZGERALD'),
    dict(art='pooh.png', bottom=True, out='winnie-the-pooh-cover.jpg', top=['WINNIE-THE-POOH'], small=None, author='A. A. MILNE'),
    dict(art='tarzan.png', bottom=True, out='tarzan-of-the-apes-cover.jpg', top=['TARZAN OF','THE APES'], small=None, author='EDGAR RICE BURROUGHS'),
    dict(art='tom.png', bottom=True, out='tom-sawyer-cover.jpg', top=['TOM SAWYER'], small=None, author='MARK TWAIN'),
    dict(art='huck.png', bottom=True, out='huckleberry-finn-cover.jpg', top=['HUCKLEBERRY','FINN'], small=None, author='MARK TWAIN'),
    dict(art='meditations.png', out='meditations-cover.jpg', top=['MEDITATIONS'], small=None, author='MARCUS AURELIUS'),
    dict(art='quixote.png', out='don-quixote-cover.jpg', top=['DON QUIXOTE'], small=None, author='MIGUEL DE CERVANTES'),
    dict(art='eighty.png', out='around-the-world-in-80-days-cover.jpg', top=['AROUND THE WORLD', 'IN 80 DAYS'], small=None, author='JULES VERNE'),
    dict(art='monte.png', out='count-of-monte-cristo-cover.jpg', top=['THE COUNT OF', 'MONTE CRISTO'], small=None, author='ALEXANDRE DUMAS'),
    dict(art='crime.png', out='crime-and-punishment-cover.jpg', top=['CRIME AND', 'PUNISHMENT'], small=None, author='FYODOR DOSTOEVSKY'),
    dict(art='warpeace.png', out='war-and-peace-cover.jpg', top=['WAR AND','PEACE'], small=None, author='LEO TOLSTOY'),
    dict(art='gulliver.png', out='gullivers-travels-cover.jpg', top=['GULLIVER’S','TRAVELS'], small=None, author='JONATHAN SWIFT'),
    dict(art='lesmis.png', out='les-miserables-cover.jpg', top=['LES','MISÉRABLES'], small=None, author='VICTOR HUGO'),
    dict(art='frankenstein.png', out='frankenstein-cover.jpg', top=['FRANKENSTEIN'], small=None, author='MARY SHELLEY'),
    dict(art='scarlet.png', out='the-scarlet-letter-cover.jpg', top=['THE SCARLET','LETTER'], small=None, author='NATHANIEL HAWTHORNE'),
    dict(art='heidi.png', out='heidi-cover.jpg', top=['HEIDI'], small=None, author='JOHANNA SPYRI'),
    dict(art='anne.png', out='anne-of-green-gables-cover.jpg', top=['ANNE OF', 'GREEN GABLES'], small=None, author='L. M. MONTGOMERY'),
    dict(art='janeeyre.png', out='jane-eyre-cover.jpg', top=['JANE EYRE'], small=None, author='CHARLOTTE BRONTË'),
    dict(art='crusoe.png', out='robinson-crusoe-cover.jpg', top=['ROBINSON', 'CRUSOE'], small=None, author='DANIEL DEFOE'),
    dict(art='jungle.png', out='the-jungle-book-cover.jpg', top=['THE JUNGLE', 'BOOK'], small=None, author='RUDYARD KIPLING'),
    dict(art='franklin.png', out='the-autobiography-of-benjamin-franklin-cover.jpg', top=['THE AUTOBIOGRAPHY','OF BENJAMIN FRANKLIN'], small=None, author='WRITTEN BY HIMSELF'),
    dict(art='wealth.png', out='the-science-of-getting-rich-cover.jpg', top=['THE SCIENCE OF','GETTING RICH'], small=None, author='WALLACE D. WATTLES'),
    dict(art='artofwar.png', out='the-art-of-war-cover.jpg', top=['THE ART','OF WAR'], small=None, author='SUN TZU'),
    dict(art='prince.png', out='the-prince-cover.jpg', top=['THE PRINCE'], small=None, author='NICCOL\u00d2 MACHIAVELLI'),
    dict(art='speaking.png', out='the-art-of-public-speaking-cover.jpg', top=['THE ART OF','PUBLIC SPEAKING'], small=None, author='DALE CARNEGIE & J. BERG ESENWEIN'),
    dict(art='dreams.png', out='the-interpretation-of-dreams-cover.jpg', top=['THE INTERPRETATION','OF DREAMS'], small=None, author='SIGMUND FREUD'),
    dict(art='crowd.png', out='the-crowd-cover.jpg', top=['THE CROWD'], small=None, below='A STUDY OF THE POPULAR MIND', author='GUSTAVE LE BON'),
]

def spaced_width(d, text, font, track):
    return sum(d.textlength(c, font=font) for c in text) + track * (len(text) - 1)

def draw_spaced(d, text, cx, y, size, track_frac, max_w, fill=CREAM):
    track = size * track_frac
    while True:
        font = ImageFont.truetype(FONT, size)
        w = spaced_width(d, text, font, track)
        if w <= max_w or size < 20: break
        size -= 2; track = size * track_frac
    x = cx - w / 2
    for c in text:
        d.text((x, y), c, font=font, fill=fill)
        x += d.textlength(c, font=font) + track
    return size

def scrim(im, top_h, bottom_h):
    over = Image.new('RGBA', im.size, (0, 0, 0, 0))
    px = over.load()
    for y in range(H):
        a = 0
        if y < top_h: a = int(170 * (1 - y / top_h) ** 1.6)
        elif y > H - bottom_h: a = int(170 * ((y - (H - bottom_h)) / bottom_h) ** 1.6)
        if a:
            for x in range(W): px[x, y] = (0, 0, 0, a)
    return Image.alpha_composite(im.convert('RGBA'), over)


def walden_art():
    """Original night-pond artwork (no source image): deep green-blue sky, moon, pines, still water."""
    import random
    random.seed(7)
    im = Image.new('RGB', (W, H))
    px = im.load()
    horizon = int(H * 0.62)
    for y in range(H):
        if y < horizon:
            t = y / horizon
            c = (int(10 + 26 * t), int(22 + 52 * t), int(40 + 44 * t))
        else:
            t = (y - horizon) / (H - horizon)
            c = (int(22 - 10 * t), int(46 - 20 * t), int(60 - 24 * t))
        for x in range(W): px[x, y] = c
    d = ImageDraw.Draw(im, 'RGBA')
    for _ in range(140):
        x, y, r = random.randint(0, W), random.randint(0, horizon - 60), random.choice([1, 1, 2])
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, random.randint(90, 230)))
    mx, my, mr = 700, 470, 78
    glow = Image.new('RGBA', im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    gd.ellipse([mx - 230, my - 230, mx + 230, my + 230], fill=(255, 235, 180, 70))
    im = Image.alpha_composite(im.convert('RGBA'), glow.filter(ImageFilter.GaussianBlur(60)))
    d = ImageDraw.Draw(im, 'RGBA')
    d.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=(247, 236, 200, 255))
    # far tree line and pines
    pts = [(0, horizon)]
    x = 0
    while x < W:
        h = random.randint(40, 95); pts += [(x + 12, horizon - h), (x + 26, horizon)]; x += 26
    d.polygon(pts + [(W, horizon)], fill=(8, 20, 24, 255))
    for px0, ph in ((90, 330), (210, 250), (860, 360), (960, 270)):
        for k in range(7):
            w = 30 + k * 16; yy = horizon - ph + k * (ph // 7)
            d.polygon([(px0, yy - 38), (px0 - w, yy + ph // 7), (px0 + w, yy + ph // 7)], fill=(5, 14, 17, 255))
        d.rectangle([px0 - 5, horizon - 40, px0 + 5, horizon + 6], fill=(5, 14, 17, 255))
    # water reflection of the moon and ripples
    for i in range(26):
        yy = horizon + 18 + i * 17
        if yy > H - 210: break
        ww = max(10, int(150 * (1 - i / 30)) + random.randint(-14, 14))
        d.rounded_rectangle([mx - ww, yy, mx + ww, yy + 4], 2, fill=(247, 236, 200, max(20, 150 - i * 6)))
    for i in range(16):
        yy = horizon + 30 + i * 50 + random.randint(-8, 8)
        if yy > H - 210: continue
        xx = random.randint(40, W - 240)
        d.rounded_rectangle([xx, yy, xx + random.randint(90, 230), yy + 2], 1, fill=(160, 200, 205, 36))
    return im.convert('RGB')

def wuthering_art():
    """Original moor artwork: stormy dark sky, pale moon behind cloud, heather hills, lone house with one lit window."""
    import random
    random.seed(11)
    im = Image.new('RGB', (W, H))
    px = im.load()
    horizon = int(H * 0.66)
    for y in range(H):
        t = min(1, y / horizon)
        c = (int(18 + 40 * t), int(20 + 38 * t), int(34 + 46 * t)) if y < horizon else (int(18 - 6 * ((y-horizon)/(H-horizon))), int(16 - 4 * ((y-horizon)/(H-horizon))), int(22 - 6 * ((y-horizon)/(H-horizon))))
        for x in range(W): px[x, y] = c
    mx, my = 640, 520
    glow = Image.new('RGBA', im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    gd.ellipse([mx-260, my-260, mx+260, my+260], fill=(210, 215, 235, 80))
    im = Image.alpha_composite(im.convert('RGBA'), glow.filter(ImageFilter.GaussianBlur(70)))
    d = ImageDraw.Draw(im, 'RGBA')
    d.ellipse([mx-70, my-70, mx+70, my+70], fill=(236, 236, 242, 255))
    clouds = Image.new('RGBA', im.size, (0, 0, 0, 0)); cd = ImageDraw.Draw(clouds)
    for _ in range(46):
        x, y = random.randint(-100, W), random.randint(300, 760)
        w, h = random.randint(260, 560), random.randint(26, 60)
        cd.ellipse([x, y, x+w, y+h], fill=(14, 15, 26, random.randint(120, 200)))
    im = Image.alpha_composite(im, clouds.filter(ImageFilter.GaussianBlur(22)))
    d = ImageDraw.Draw(im, 'RGBA')
    # rolling hills (far to near)
    for base, amp, col in ((horizon-40, 50, (24, 22, 36)), (horizon+10, 70, (15, 14, 24)), (horizon+120, 90, (9, 9, 15))):
        pts = [(0, H)]
        ph = random.random() * 6
        import math
        for x in range(0, W + 8, 8):
            pts.append((x, base - amp * (0.5 + 0.5 * math.sin(x / 190 + ph)) - amp * 0.3 * math.sin(x / 61 + ph * 2)))
        pts.append((W, H))
        d.polygon(pts, fill=col + (255,))
    # house on the far ridge
    hx, hy = 300, horizon - 62
    d.polygon([(hx-70, hy+62), (hx-70, hy), (hx, hy-48), (hx+70, hy), (hx+70, hy+62)], fill=(6, 6, 11, 255))
    d.rectangle([hx+36, hy-52, hx+52, hy-8], fill=(6, 6, 11, 255))
    d.rectangle([hx-14, hy+14, hx+6, hy+36], fill=(244, 190, 96, 255))
    wg = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(wg).ellipse([hx-60, hy-20, hx+50, hy+70], fill=(244, 190, 96, 70))
    im = Image.alpha_composite(im, wg.filter(ImageFilter.GaussianBlur(18)))
    d = ImageDraw.Draw(im, 'RGBA')
    # bent lone tree
    d.line([(840, H-300), (850, H-420), (810, H-520)], fill=(4, 4, 8, 255), width=16)
    for a, b in (((850, H-420), (930, H-480)), ((830, H-480), (760, H-540)), ((820, H-520), (880, H-590))):
        d.line([a, b], fill=(4, 4, 8, 255), width=8)
    # heather specks
    for _ in range(900):
        x, y = random.randint(0, W), random.randint(horizon+40, H-120)
        d.ellipse([x, y, x+3, y+2], fill=(90, 60, 110, random.randint(40, 110)))
    return im.convert('RGB')

def peter_art():
    """Original Neverland night: deep blue sky, big moon, second star, clouds, pirate ship silhouette, London rooftops."""
    import random, math
    random.seed(5)
    im = Image.new('RGB', (W, H)); px = im.load()
    for y in range(H):
        t = y / H
        c = (int(8 + 30 * t), int(16 + 44 * t), int(48 + 66 * t))
        for x in range(W): px[x, y] = c
    d = ImageDraw.Draw(im, 'RGBA')
    for _ in range(220):
        x, y, r = random.randint(0, W), random.randint(0, 1000), random.choice([1, 1, 2, 2, 3])
        d.ellipse([x-r, y-r, x+r, y+r], fill=(255, 255, 255, random.randint(80, 240)))
    mx, my = 640, 700
    glow = Image.new('RGBA', im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    gd.ellipse([mx-300, my-300, mx+300, my+300], fill=(255, 236, 180, 90))
    im = Image.alpha_composite(im.convert('RGBA'), glow.filter(ImageFilter.GaussianBlur(70)))
    d = ImageDraw.Draw(im, 'RGBA')
    d.ellipse([mx-110, my-110, mx+110, my+110], fill=(250, 240, 205, 255))
    # second star to the right
    sx, sy = 880, 420
    for r, a in ((46, 40), (26, 90), (12, 255)):
        d.ellipse([sx-r, sy-r, sx+r, sy+r], fill=(255, 250, 220, a))
    d.polygon([(sx, sy-60), (sx+8, sy-8), (sx+60, sy), (sx+8, sy+8), (sx, sy+60), (sx-8, sy+8), (sx-60, sy), (sx-8, sy-8)], fill=(255, 252, 230, 255))
    # clouds
    cl = Image.new('RGBA', im.size, (0, 0, 0, 0)); cd = ImageDraw.Draw(cl)
    for _ in range(30):
        x, y = random.randint(-100, W), random.randint(780, 1180)
        cd.ellipse([x, y, x+random.randint(240, 520), y+random.randint(30, 70)], fill=(120, 140, 190, random.randint(40, 90)))
    im = Image.alpha_composite(im, cl.filter(ImageFilter.GaussianBlur(20)))
    d = ImageDraw.Draw(im, 'RGBA')
    # pirate ship in front of the moon
    ink = (6, 10, 24, 255)
    bx, by = 600, 790
    d.polygon([(bx-190, by), (bx+190, by), (bx+140, by+60), (bx-140, by+60)], fill=ink)
    d.line([(bx+190, by), (bx+250, by-40)], fill=ink, width=10)
    for mxx, mh in ((bx-90, 300), (bx+10, 360), (bx+110, 290)):
        d.line([(mxx, by), (mxx, by-mh)], fill=ink, width=8)
        d.polygon([(mxx-5, by-mh+20), (mxx-70, by-mh+60), (mxx-70, by-60), (mxx-5, by-70)], fill=ink)
        d.polygon([(mxx+5, by-mh+20), (mxx+70, by-mh+60), (mxx+70, by-60), (mxx+5, by-70)], fill=ink)
    d.polygon([(bx+10, by-360), (bx+60, by-345), (bx+10, by-330)], fill=ink)
    # rooftops of London
    pts = [(0, H)]
    x = 0; y = 1250
    while x < W:
        w = random.randint(70, 150); h = random.randint(0, 80)
        pts += [(x, y - h), (x + w//2, y - h - random.randint(30, 60)), (x + w, y - h)]; x += w
    pts += [(W, H)]
    d.polygon(pts, fill=(4, 6, 14, 255))
    for cx in (140, 430, 760, 930):
        d.rectangle([cx, 1150, cx+26, 1260], fill=(4, 6, 14, 255))
    for _ in range(14):
        x, y = random.randint(20, W-40), random.randint(1290, 1380)
        d.rectangle([x, y, x+10, y+14], fill=(244, 196, 110, 220))
    return im.convert('RGB')

def great_art():
    """Original misty marsh at dusk: pale low sun, mist, tombstones, gibbet post, river, lone figure."""
    import random, math
    random.seed(3)
    im = Image.new('RGB', (W, H)); px = im.load()
    horizon = int(H * 0.68)
    for y in range(H):
        if y < horizon:
            t = y / horizon
            c = (int(40 + 150 * t ** 2), int(44 + 100 * t ** 2), int(62 + 50 * t ** 2))
        else:
            t = (y - horizon) / (H - horizon)
            c = (int(40 - 24 * t), int(40 - 22 * t), int(44 - 24 * t))
        for x in range(W): px[x, y] = c
    d = ImageDraw.Draw(im, 'RGBA')
    sx, sy = 300, horizon - 20
    glow = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(glow).ellipse([sx-260, sy-260, sx+260, sy+260], fill=(255, 210, 150, 120))
    im = Image.alpha_composite(im.convert('RGBA'), glow.filter(ImageFilter.GaussianBlur(60)))
    d = ImageDraw.Draw(im, 'RGBA')
    d.ellipse([sx-55, sy-55, sx+55, sy+55], fill=(255, 226, 180, 255))
    # river band
    d.rectangle([0, horizon, W, horizon + 40], fill=(120, 120, 130, 255))
    pts = [(0, H)]
    for x in range(0, W + 8, 8):
        pts.append((x, horizon + 40 + 18 * math.sin(x / 130) + 9 * math.sin(x / 41)))
    pts.append((W, H)); d.polygon(pts, fill=(22, 22, 26, 255))
    ink = (10, 10, 14, 255)
    # gibbet on the far shore
    gx, gy = 780, horizon + 6
    d.line([(gx, gy), (gx, gy-190)], fill=ink, width=10)
    d.line([(gx-8, gy-190), (gx-90, gy-190)], fill=ink, width=8)
    d.line([(gx, gy-140), (gx-50, gy-190)], fill=ink, width=5)
    d.line([(gx-86, gy-190), (gx-86, gy-150)], fill=ink, width=3)
    # tombstones
    for x, y, w, h in ((140, 1180, 70, 130), (260, 1230, 60, 100), (860, 1210, 80, 140), (700, 1290, 56, 90), (470, 1330, 90, 150)):
        d.rounded_rectangle([x, y, x+w, y+h], 22, fill=ink)
        d.rectangle([x, y+h//2, x+w, y+h], fill=ink)
    # lone small figure with cap
    fx, fy = 560, 1150
    d.ellipse([fx-14, fy-62, fx+14, fy-34], fill=ink)
    d.polygon([(fx-22, fy-34), (fx+22, fy-34), (fx+30, fy+70), (fx-30, fy+70)], fill=ink)
    # mist
    ml = Image.new('RGBA', im.size, (0, 0, 0, 0)); md = ImageDraw.Draw(ml)
    for _ in range(28):
        x, y = random.randint(-200, W), random.randint(horizon-90, horizon+160)
        md.ellipse([x, y, x+random.randint(300, 640), y+random.randint(30, 70)], fill=(210, 205, 200, random.randint(40, 80)))
    im = Image.alpha_composite(im, ml.filter(ImageFilter.GaussianBlur(26)))
    return im.convert('RGB')


def dorian_art():
    """Original gilded portrait: ornate gold frame holding a dark, shadowed figure, deep green wall, candle glow."""
    import random, math
    random.seed(9)
    im = Image.new('RGB', (W, H)); px = im.load()
    for y in range(H):
        for x in range(W):
            r = math.hypot(x - W/2, y - H*0.52) / 900
            px[x, y] = (int(14 + 20 * max(0, 1 - r)), int(36 + 44 * max(0, 1 - r)), int(30 + 34 * max(0, 1 - r)))
    d = ImageDraw.Draw(im, 'RGBA')
    L, T, R, B = 190, 330, 834, 1210
    for i, col in enumerate(((120, 84, 28), (196, 152, 62), (240, 206, 118), (150, 108, 40), (210, 170, 78))):
        o = i * 14
        d.rounded_rectangle([L+o-40, T+o-40, R-o+40, B-o+40], 18, outline=col + (255,), width=14)
    d.rectangle([L+34, T+34, R-34, B-34], fill=(10, 8, 8, 255))
    # canvas: dark gradient and a shadowed figure, face softly lit
    cv = Image.new('RGBA', im.size, (0, 0, 0, 0)); cd = ImageDraw.Draw(cv)
    cx, cy = W // 2, 640
    cd.ellipse([cx-210, cy-210, cx+210, cy+210], fill=(150, 90, 40, 70))
    im = Image.alpha_composite(im.convert('RGBA'), cv.filter(ImageFilter.GaussianBlur(70)))
    d = ImageDraw.Draw(im, 'RGBA')
    d.polygon([(cx-210, B-34), (cx-170, 900), (cx-70, 820), (cx+70, 820), (cx+170, 900), (cx+210, B-34)], fill=(24, 20, 22, 255))
    d.ellipse([cx-76, 560, cx+76, 760], fill=(168, 124, 96, 255))
    d.chord([cx-84, 540, cx+84, 700], 180, 360, fill=(40, 28, 20, 255))
    d.rectangle([cx-26, 740, cx+26, 830], fill=(150, 108, 84, 255))
    shade = Image.new('RGBA', im.size, (0, 0, 0, 0)); sd = ImageDraw.Draw(shade)
    sd.ellipse([cx-8, 540, cx+120, 800], fill=(0, 0, 0, 150))
    im = Image.alpha_composite(im, shade.filter(ImageFilter.GaussianBlur(20)))
    d = ImageDraw.Draw(im, 'RGBA')
    # a creeping crack of decay across the lower canvas
    for k in range(5):
        x = cx - 150 + k * 70
        d.line([(x, B-34), (x+random.randint(-30, 30), 1020), (x+random.randint(-40, 40), 940)], fill=(90, 70, 40, 90), width=3)
    # white flower lying at the foot of the frame
    fx, fy = 300, 1275
    for a in range(0, 360, 60):
        px_, py_ = fx + 22 * math.cos(math.radians(a)), fy + 22 * math.sin(math.radians(a))
        d.ellipse([px_-16, py_-16, px_+16, py_+16], fill=(240, 236, 224, 255))
    d.ellipse([fx-9, fy-9, fx+9, fy+9], fill=(214, 170, 70, 255))
    return im.convert('RGB')

def oz_art():
    """Original Emerald City cover: twilight sky, glowing green towers, winding yellow brick road, poppies."""
    import random, math
    random.seed(21)
    im = Image.new('RGB', (W, H)); px = im.load()
    hz = int(H * 0.60)
    for y in range(H):
        if y < hz:
            t = y / hz
            c = (int(10 + 20 * t), int(40 + 90 * t), int(70 + 60 * t))
        else:
            t = (y - hz) / (H - hz)
            c = (int(30 - 14 * t), int(70 - 30 * t), int(34 - 14 * t))
        for x in range(W): px[x, y] = c
    d = ImageDraw.Draw(im, 'RGBA')
    for _ in range(90):
        x, y, r = random.randint(0, W), random.randint(0, hz - 120), random.choice([1, 1, 2])
        d.ellipse([x-r, y-r, x+r, y+r], fill=(255, 255, 255, random.randint(80, 220)))
    cx = W // 2
    glow = Image.new('RGBA', im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    gd.ellipse([cx-380, hz-420, cx+380, hz+80], fill=(90, 255, 170, 120))
    im = Image.alpha_composite(im.convert('RGBA'), glow.filter(ImageFilter.GaussianBlur(70)))
    d = ImageDraw.Draw(im, 'RGBA')
    # emerald city towers
    base = hz + 6
    for x0, w, h, spire in ((cx-250, 70, 190, 70), (cx-170, 60, 270, 90), (cx-100, 80, 340, 120), (cx-10, 20, 480, 0), (cx+20, 80, 330, 110), (cx+110, 60, 260, 90), (cx+180, 70, 190, 70)):
        col = (44, 190, 120, 255)
        d.rectangle([x0, base - h, x0 + w, base], fill=col)
        d.polygon([(x0 - 4, base - h), (x0 + w // 2, base - h - spire), (x0 + w + 4, base - h)], fill=(70, 225, 150, 255))
        for k in range(4):
            wy = base - h + 30 + k * max(30, h // 5)
            if wy < base - 20: d.rectangle([x0 + w // 2 - 5, wy, x0 + w // 2 + 5, wy + 16], fill=(255, 245, 190, 230))
    d.polygon([(cx-5, base-480), (cx+25, base-420), (cx-5, base-380)], fill=(250, 220, 90, 255))
    # fields
    d.rectangle([0, hz, W, H], fill=(26, 62, 34, 255))
    # winding yellow brick road in perspective
    pts_l, pts_r = [], []
    for i in range(0, 101):
        t = i / 100
        y = hz + 6 + (H - hz) * t ** 1.5
        wdt = 14 + 330 * t ** 1.6
        x = cx + math.sin(t * 5.2) * 160 * (1 - t) ** 0.9 + (t * 0) 
        pts_l.append((x - wdt / 2, y)); pts_r.append((x + wdt / 2, y))
    d.polygon(pts_l + pts_r[::-1], fill=(232, 190, 60, 255))
    for i in range(6, 100, 3):
        a, b = pts_l[i], pts_r[i]
        d.line([a, b], fill=(160, 112, 30, 150), width=2)
    # poppies
    for _ in range(420):
        y = random.randint(hz + 30, H - 140)
        x = random.randint(0, W)
        t = (y - hz) / (H - hz)
        i = min(100, max(0, int(100 * (t ** (1 / 1.5)))))
        if pts_l[i][0] - 20 < x < pts_r[i][0] + 20: continue
        r = 2 + int(7 * t)
        d.ellipse([x-r, y-r, x+r, y+r], fill=(220, 40, 50, 230))
    return im.convert('RGB')

def carmilla_art():
    """Original: huge pale moon, castle on a crag with one blood-red window, pines, ground mist."""
    import random, math
    random.seed(11)
    im = Image.new('RGB', (W, H)); px = im.load()
    for y in range(H):
        t = y / H
        c = (int(10 + 34 * t ** 2), int(14 + 14 * t ** 2), int(30 + 30 * t ** 1.5))
        for x in range(W): px[x, y] = c
    im = im.convert('RGBA')
    mx, my, mr = 640, 560, 210
    glow = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(glow).ellipse([mx-380, my-380, mx+380, my+380], fill=(190, 205, 235, 110))
    im = Image.alpha_composite(im, glow.filter(ImageFilter.GaussianBlur(80)))
    d = ImageDraw.Draw(im, 'RGBA')
    for _ in range(140):
        x, y = random.randint(0, W), random.randint(0, 900)
        if (x-mx)**2 + (y-my)**2 > (mr+60)**2:
            r = random.choice((1, 1, 2)); d.ellipse([x-r, y-r, x+r, y+r], fill=(230, 235, 255, random.randint(90, 220)))
    d.ellipse([mx-mr, my-mr, mx+mr, my+mr], fill=(232, 236, 245, 255))
    for cx, cy, r in ((mx-70, my-50, 44), (mx+60, my+40, 58), (mx-20, my+100, 30), (mx+90, my-90, 26)):
        d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=(206, 212, 226, 255))
    ink = (6, 8, 16, 255)
    # crag and castle
    d.polygon([(120, 1250), (200, 980), (300, 900), (420, 880), (520, 960), (600, 1250)], fill=ink)
    d.rectangle([250, 700, 330, 900], fill=ink); d.polygon([(240, 700), (290, 610), (340, 700)], fill=ink)
    d.rectangle([340, 760, 470, 900], fill=ink)
    for tx in (340, 380, 420, 456): d.rectangle([tx, 740, tx+14, 764], fill=ink)
    d.rectangle([160, 780, 230, 930], fill=ink); d.polygon([(150, 780), (195, 710), (240, 780)], fill=ink)
    d.rectangle([282, 760, 296, 790], fill=(214, 40, 48, 255))
    d.rectangle([186, 830, 196, 852], fill=(240, 190, 90, 220))
    d.rectangle([380, 810, 392, 836], fill=(240, 190, 90, 200))
    # pine forest
    def pine(x, base, h):
        w = h * 0.34
        for i in range(5):
            top = base - h + i * h * 0.17; bw = w * (0.35 + i * 0.17)
            d.polygon([(x, top), (x - bw, top + h * 0.28), (x + bw, top + h * 0.28)], fill=ink)
        d.rectangle([x-5, base-10, x+5, base+20], fill=ink)
    for x in range(-20, W + 40, 46):
        pine(x + random.randint(-10, 10), random.randint(1270, 1330), random.randint(220, 380))
    d.rectangle([0, 1320, W, H], fill=ink)
    ml = Image.new('RGBA', im.size, (0, 0, 0, 0)); md = ImageDraw.Draw(ml)
    for _ in range(26):
        x, y = random.randint(-200, W), random.randint(1130, 1330)
        md.ellipse([x, y, x+random.randint(300, 640), y+random.randint(30, 70)], fill=(200, 205, 225, random.randint(35, 75)))
    im = Image.alpha_composite(im, ml.filter(ImageFilter.GaussianBlur(26)))
    return im.convert('RGB')

def time_art():
    """Original: star trails wheeling over a far-future dusk, white sphinx on a pedestal, glowing clock rings."""
    import random, math
    random.seed(5)
    im = Image.new('RGB', (W, H)); px = im.load()
    hz = int(H * 0.74)
    for y in range(H):
        if y < hz:
            t = y / hz
            c = (int(12 + 200 * t ** 3), int(18 + 110 * t ** 2.4), int(46 + 40 * t))
        else:
            t = (y - hz) / (H - hz)
            c = (int(30 - 18 * t), int(34 - 20 * t), int(40 - 20 * t))
        for x in range(W): px[x, y] = c
    im = im.convert('RGBA')
    cx, cy = 512, 520
    tr = Image.new('RGBA', im.size, (0, 0, 0, 0)); td = ImageDraw.Draw(tr)
    for i in range(70):
        r = random.randint(60, 900); a0 = random.uniform(0, 360); span = random.uniform(30, 110)
        td.arc([cx-r, cy-r, cx+r, cy+r], a0, a0 + span, fill=(235, 225, 190, random.randint(60, 190)), width=random.choice((1, 2, 2, 3)))
    for r in (150, 230, 310):
        td.ellipse([cx-r, cy-r, cx+r, cy+r], outline=(255, 210, 120, 120), width=3)
    for k in range(12):
        a = k * math.pi / 6
        td.line([(cx + 150*math.cos(a), cy + 150*math.sin(a)), (cx + 310*math.cos(a), cy + 310*math.sin(a))], fill=(255, 210, 120, 110), width=3)
    td.line([(cx, cy), (cx + 120*math.cos(-1.2), cy + 120*math.sin(-1.2))], fill=(255, 230, 160, 230), width=8)
    td.line([(cx, cy), (cx + 200*math.cos(0.5), cy + 200*math.sin(0.5))], fill=(255, 230, 160, 230), width=5)
    td.ellipse([cx-12, cy-12, cx+12, cy+12], fill=(255, 235, 170, 255))
    im = Image.alpha_composite(im, tr.filter(ImageFilter.GaussianBlur(1.2)))
    d = ImageDraw.Draw(im, 'RGBA')
    ink = (8, 8, 14, 255)
    pts = [(0, H), (0, hz + 30)]
    for x in range(0, W + 16, 16): pts.append((x, hz + 30 + 16 * math.sin(x / 150) + 8 * math.sin(x / 47)))
    pts += [(W, H)]; d.polygon(pts, fill=ink)
    # white sphinx on a pedestal
    px0, py0 = 690, hz + 18
    d.rectangle([px0-90, py0-70, px0+90, py0+10], fill=(222, 220, 214, 255))
    d.rectangle([px0-70, py0-100, px0+70, py0-70], fill=(236, 234, 228, 255))
    d.rounded_rectangle([px0-60, py0-150, px0+50, py0-100], 18, fill=(238, 236, 230, 255))
    d.ellipse([px0+14, py0-196, px0+64, py0-146], fill=(238, 236, 230, 255))
    d.polygon([(px0-60, py0-150), (px0-100, py0-120), (px0-100, py0-100), (px0-60, py0-100)], fill=(226, 224, 218, 255))
    d.polygon([(px0+10, py0-150), (px0+80, py0-196), (px0+90, py0-170), (px0+40, py0-146)], fill=(226, 224, 218, 255))
    # lone traveller with machine
    mx, my = 250, hz + 56
    d.rectangle([mx-46, my-44, mx+46, my+6], fill=(26, 24, 22, 255))
    d.line([(mx-46, my-44), (mx-46, my-92)], fill=(26, 24, 22, 255), width=6)
    d.line([(mx+46, my-44), (mx+46, my-92)], fill=(26, 24, 22, 255), width=6)
    d.ellipse([mx-52, my-100, mx+52, my-86], outline=(220, 170, 90, 255), width=4)
    ml = Image.new('RGBA', im.size, (0, 0, 0, 0)); md = ImageDraw.Draw(ml)
    for _ in range(18):
        x, y = random.randint(-200, W), random.randint(hz-30, hz+90)
        md.ellipse([x, y, x+random.randint(300, 600), y+random.randint(24, 54)], fill=(235, 210, 190, random.randint(30, 60)))
    im = Image.alpha_composite(im, ml.filter(ImageFilter.GaussianBlur(24)))
    return im.convert('RGB')

def _grad(top, bot, hz=None):
    im = Image.new('RGB', (W, H)); px = im.load(); hz = hz or H
    for y in range(H):
        t = min(1, y / hz)
        c = tuple(int(a + (b - a) * t) for a, b in zip(top, bot))
        for x in range(W): px[x, y] = c
    return im

def _blur_layer(im, draw_fn, radius):
    lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); draw_fn(ImageDraw.Draw(lay))
    return Image.alpha_composite(im.convert('RGBA'), lay.filter(ImageFilter.GaussianBlur(radius)))

def alice_art():
    """Original: giant brass pocket watch among falling playing cards, deep violet-to-teal well."""
    import random, math
    random.seed(21)
    im = _grad((26, 14, 52), (16, 70, 82), H)
    im = _blur_layer(im, lambda d: d.ellipse([112, 420, 912, 1220], fill=(255, 205, 120, 70)), 90)
    d = ImageDraw.Draw(im, 'RGBA')
    cx, cy, R = 512, 840, 300
    d.ellipse([cx-60, cy-R-130, cx+60, cy-R-10], outline=(212, 170, 80, 255), width=14)
    d.rectangle([cx-26, cy-R-20, cx+26, cy-R+10], fill=(212, 170, 80, 255))
    d.ellipse([cx-R-22, cy-R-22, cx+R+22, cy+R+22], fill=(176, 132, 52, 255))
    d.ellipse([cx-R, cy-R, cx+R, cy+R], fill=(244, 234, 208, 255))
    d.ellipse([cx-R+26, cy-R+26, cx+R-26, cy+R-26], outline=(120, 90, 40, 255), width=4)
    for k in range(60):
        a = k * math.pi / 30; r0 = R - 34 - (30 if k % 5 == 0 else 14)
        d.line([(cx + r0*math.cos(a), cy + r0*math.sin(a)), (cx + (R-34)*math.cos(a), cy + (R-34)*math.sin(a))], fill=(60, 40, 20, 255), width=6 if k % 5 == 0 else 3)
    for ang, ln, w in ((-2.9, 150, 14), (-1.35, 215, 9)):
        d.line([(cx, cy), (cx + ln*math.cos(ang), cy + ln*math.sin(ang))], fill=(40, 28, 20, 255), width=w)
    d.ellipse([cx-16, cy-16, cx+16, cy+16], fill=(40, 28, 20, 255))
    def card(x, y, ang, sc):
        w, h = 120*sc, 176*sc
        pts = [(-w/2, -h/2), (w/2, -h/2), (w/2, h/2), (-w/2, h/2)]
        c, sn = math.cos(ang), math.sin(ang)
        d.polygon([(x + px*c - py*sn, y + px*sn + py*c) for px, py in pts], fill=(246, 240, 228, 235), outline=(40, 30, 40, 255))
        r = 20*sc
        for ox in (-r*0.55, r*0.55):
            hx, hy = x + ox*c, y + ox*sn
            d.ellipse([hx-r*0.6, hy-r*0.7, hx+r*0.6, hy+r*0.5], fill=(190, 30, 50, 255))
        d.polygon([(x - r*1.15*c + r*0.1*sn, y - r*1.15*sn - r*0.1*c), (x + r*1.15*c + r*0.1*sn, y + r*1.15*sn - r*0.1*c), (x - r*0.3*sn, y + r*1.35*c)], fill=(190, 30, 50, 255))
    for x, y, a, sc in ((150, 640, .5, .9), (880, 560, -.6, 1.0), (110, 1180, -.4, .8), (900, 1130, .7, 1.1), (840, 920, .2, .6), (200, 920, -.8, .6), (700, 1330, -.3, .8), (330, 1360, .5, .7)):
        card(x, y, a, sc)
    return im.convert('RGB')

def wind_art():
    """Original: willows over a calm river at dusk, a little rowing boat with a lantern."""
    import random, math
    random.seed(8)
    hz = int(H * 0.62)
    im = _grad((30, 52, 86), (238, 170, 120), hz)
    px = im.load()
    for y in range(hz, H):
        t = (y - hz) / (H - hz)
        c = (int(70 - 50 * t), int(86 - 56 * t), int(110 - 60 * t))
        for x in range(W): px[x, y] = c
    d = ImageDraw.Draw(im, 'RGBA')
    d.ellipse([650, hz-130, 810, hz+30], fill=(255, 224, 170, 255))
    for col, base, amp in (((70, 88, 112, 255), hz-10, 60), ((40, 58, 70, 255), hz+10, 40)):
        pts = [(0, hz+20)]
        for x in range(0, W+20, 20): pts.append((x, base - amp * (0.5 + 0.5*math.sin(x/170 + base))))
        pts += [(W, hz+20)]; d.polygon(pts, fill=col)
    for k in range(60):
        y = hz + 20 + k * 11
        for _ in range(5):
            x = random.randint(0, W); l = random.randint(40, 160)
            d.line([(x, y), (x+l, y)], fill=(255, 220, 180, 30 + int(40 * (1 - k/60))), width=2)
    ink = (14, 26, 28, 255)
    def willow(x, base, h, side):
        d.polygon([(x-18, base), (x+18, base), (x+8, base-h), (x-8, base-h)], fill=ink)
        for _ in range(70):
            a = random.uniform(-1.2, 1.2); ox = x + a * 120 * side * 0 + random.uniform(-30, 30)
            pts = []; sx, sy = x + random.uniform(-14, 14), base - h + random.uniform(0, 80)
            dx = random.uniform(40, 150) * (1 if random.random() > .5 else -1)
            for t in range(0, 11):
                pts.append((sx + dx * math.sin(t/10 * 1.4), sy + t * random.uniform(24, 34)))
            d.line(pts, fill=(18, 34, 30, 255), width=3)
    willow(110, hz+130, 560, 1); willow(930, hz+110, 500, -1)
    # reeds
    for _ in range(46):
        x = random.choice([random.randint(0, 260), random.randint(780, W)]); y = random.randint(H-300, H-140)
        d.line([(x, y), (x + random.randint(-12, 12), y-random.randint(120, 260))], fill=ink, width=4)
    # boat + lantern
    bx, by = 520, H - 330
    glow = Image.new('RGBA', im.size, (0, 0, 0, 0)); ImageDraw.Draw(glow).ellipse([bx-170, by-230, bx+170, by+110], fill=(255, 200, 110, 120))
    im = Image.alpha_composite(im.convert('RGBA'), glow.filter(ImageFilter.GaussianBlur(40)))
    d = ImageDraw.Draw(im, 'RGBA')
    d.polygon([(bx-170, by-20), (bx+170, by-20), (bx+120, by+40), (bx-120, by+40)], fill=(58, 34, 24, 255))
    d.line([(bx-170, by-20), (bx+170, by-20)], fill=(120, 80, 50, 255), width=6)
    d.line([(bx+60, by-20), (bx+60, by-120)], fill=(30, 20, 16, 255), width=6)
    d.rectangle([bx+44, by-170, bx+76, by-124], fill=(255, 214, 130, 255), outline=(30, 20, 16, 255), width=4)
    d.line([(bx-60, by-20), (bx-210, by+80)], fill=(30, 20, 16, 255), width=6)
    return im.convert('RGB')

def garden_art():
    """Original: ivy-covered brick wall with a small arched green door, a robin, roses, twilight."""
    import random, math
    random.seed(13)
    im = _grad((36, 40, 78), (232, 176, 128), int(H * 0.45))
    d = ImageDraw.Draw(im, 'RGBA')
    wall_top, wall_bot = 520, 1250
    d.rectangle([0, wall_top, W, wall_bot], fill=(104, 58, 48, 255))
    for row, y in enumerate(range(wall_top, wall_bot, 44)):
        d.line([(0, y), (W, y)], fill=(60, 30, 28, 255), width=3)
        for x in range((row % 2) * 45, W, 90): d.line([(x, y), (x, y+44)], fill=(60, 30, 28, 255), width=3)
    for _ in range(260):
        x, y = random.randint(0, W), random.randint(wall_top, wall_bot); w = random.randint(30, 80)
        d.rectangle([x, y, x+w, y+random.randint(10, 30)], fill=(random.randint(110, 150), random.randint(60, 80), random.randint(50, 66), 90))
    dx, dy, dw, dh = 392, 760, 240, 490
    d.rectangle([dx-26, dy-10, dx+dw+26, wall_bot], fill=(70, 40, 34, 255))
    d.rectangle([dx, dy+dw//2, dx+dw, wall_bot], fill=(34, 74, 54, 255)); d.ellipse([dx, dy, dx+dw, dy+dw], fill=(34, 74, 54, 255))
    for k in range(4): d.line([(dx+30+k*60, dy+90), (dx+30+k*60, wall_bot)], fill=(24, 54, 40, 255), width=4)
    d.ellipse([dx+dw-60, 1020, dx+dw-30, 1050], fill=(214, 170, 80, 255)); d.rectangle([dx+dw-48, 1044, dx+dw-42, 1076], fill=(214, 170, 80, 255))
    d.rectangle([0, wall_bot, W, H], fill=(24, 40, 30, 255))
    def leaf(x, y, r, c):
        d.polygon([(x, y-r), (x+r*.7, y), (x, y+r*1.3), (x-r*.7, y)], fill=c)
    for _ in range(900):
        side = random.random()
        x = random.randint(0, W)
        near_door = abs(x - (dx + dw/2)) < dw/2 + 70
        y = random.randint(wall_top-30, wall_top + 140) if random.random() < .55 else random.randint(wall_top, wall_bot - 80)
        if near_door and y > dy - 20 and random.random() < .9: continue
        if not near_door and y > wall_top + 150 and (x > 330 and x < 700): continue
        if y > wall_top + 150 and random.random() < .7 and not (x < 300 or x > 740): continue
        g = random.randint(70, 130); leaf(x, y, random.randint(14, 30), (random.randint(20, 50), g, random.randint(40, 70), 255))
    for _ in range(60):
        x = random.choice([random.randint(0, 330), random.randint(700, W)]); y = random.randint(wall_top-10, wall_bot-60)
        d.ellipse([x-12, y-12, x+12, y+12], fill=(226, 120, 140, 255))
    # robin on a branch in front
    d.line([(600, 1320), (1024, 1260)], fill=(40, 26, 20, 255), width=14)
    bx, by = 800, 1230
    d.ellipse([bx-52, by-48, bx+52, by+46], fill=(122, 88, 62, 255)); d.ellipse([bx-36, by-6, bx+40, by+44], fill=(214, 88, 54, 255))
    d.ellipse([bx-58, by-76, bx-6, by-24], fill=(122, 88, 62, 255)); d.ellipse([bx-52, by-56, bx-18, by-18], fill=(214, 88, 54, 255))
    d.ellipse([bx-42, by-64, bx-34, by-56], fill=(10, 10, 10, 255)); d.polygon([(bx-58, by-52), (bx-80, by-46), (bx-58, by-44)], fill=(30, 24, 20, 255))
    d.polygon([(bx+40, by+10), (bx+112, by+30), (bx+40, by+30)], fill=(96, 70, 50, 255))
    return im.convert('RGB')

def grimm_art():
    """Original: moonlit forest, winding path to a lit cottage, a crow, red-capped toadstools."""
    import random, math
    random.seed(34)
    im = _grad((10, 14, 34), (46, 54, 84), int(H * 0.7))
    im = _blur_layer(im, lambda d: d.ellipse([520, 200, 960, 640], fill=(190, 200, 235, 90)), 70)
    d = ImageDraw.Draw(im, 'RGBA')
    d.ellipse([650, 300, 830, 480], fill=(236, 238, 246, 255))
    for _ in range(120):
        x, y = random.randint(0, W), random.randint(0, 800); r = random.choice((1, 1, 2)); d.ellipse([x-r, y-r, x+r, y+r], fill=(230, 235, 255, random.randint(80, 200)))
    ink = (6, 8, 12, 255)
    hz = 1120
    d.polygon([(0, hz-60), (240, hz-110), (520, hz-40), (800, hz-120), (W, hz-50), (W, H), (0, H)], fill=(14, 20, 24, 255))
    def tree(x, base, h, w):
        d.polygon([(x-w, base), (x+w, base), (x+w*.45, base-h), (x-w*.45, base-h)], fill=ink)
        def br(bx, by, ang, ln, depth):
            if depth == 0 or ln < 14: return
            ex, ey = bx + ln*math.cos(ang), by - ln*math.sin(ang)
            d.line([(bx, by), (ex, ey)], fill=ink, width=max(2, depth*3))
            br(ex, ey, ang + random.uniform(.3, .7), ln*.7, depth-1); br(ex, ey, ang - random.uniform(.3, .7), ln*.7, depth-1)
        for k in range(6): br(x + random.uniform(-w*.4, w*.4), base - h + random.uniform(0, h*.3), math.pi/2 + random.uniform(-1.1, 1.1), random.uniform(110, 190), 5)
    for x, b, h, w in ((40, 1180, 760, 34), (190, 1150, 620, 26), (930, 1180, 780, 36), (820, 1140, 560, 24), (990, 1100, 440, 20)):
        tree(x, b, h, w)
    # cottage
    cx, cy = 470, hz - 60
    d.rectangle([cx-110, cy-120, cx+110, cy+20], fill=(30, 24, 22, 255)); d.polygon([(cx-140, cy-120), (cx, cy-240), (cx+140, cy-120)], fill=ink)
    d.rectangle([cx+50, cy-230, cx+80, cy-160], fill=ink)
    for wx in (cx-70, cx+30):
        d.rectangle([wx, cy-90, wx+44, cy-40], fill=(255, 200, 110, 255))
    glow = Image.new('RGBA', im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    for wx in (cx-70, cx+30): gd.ellipse([wx-50, cy-140, wx+94, cy+10], fill=(255, 190, 100, 110))
    im = Image.alpha_composite(im.convert('RGBA'), glow.filter(ImageFilter.GaussianBlur(24)))
    d = ImageDraw.Draw(im, 'RGBA')
    # path
    d.polygon([(cx-18, cy+20), (cx+18, cy+20), (700, H), (260, H)], fill=(72, 66, 70, 200))
    # crow on a stump
    d.polygon([(130, 1040), (210, 1040), (200, 1180), (140, 1180)], fill=ink)
    d.ellipse([140, 990, 210, 1050], fill=(8, 8, 12, 255)); d.ellipse([196, 990, 228, 1018], fill=(8, 8, 12, 255)); d.polygon([(224, 1002), (252, 1010), (224, 1014)], fill=(200, 170, 90, 255))
    d.polygon([(140, 1030), (92, 1070), (150, 1050)], fill=(8, 8, 12, 255))
    # toadstools
    for x, y, r in ((800, 1290, 64), (900, 1330, 42), (700, 1335, 36)):
        d.rectangle([x-r*.25, y, x+r*.25, y+r*1.1], fill=(228, 220, 200, 255))
        d.pieslice([x-r, y-r*.8, x+r, y+r*.8], 180, 360, fill=(190, 36, 44, 255))
        for ox, oy, rr in ((-.45, -.25, .13), (.15, -.5, .12), (.5, -.2, .1)): d.ellipse([x+ox*r-rr*r, y+oy*r-rr*r, x+ox*r+rr*r, y+oy*r+rr*r], fill=(246, 240, 228, 255))
    return im.convert('RGB')

def _flakes(d, n, seed, ymax=H, alpha=(120, 230)):
    import random
    r = random.Random(seed)
    for _ in range(n):
        x, y, rad = r.randint(0, W), r.randint(0, ymax), r.choice((1, 2, 2, 3, 4))
        d.ellipse([x-rad, y-rad, x+rad, y+rad], fill=(240, 244, 255, r.randint(*alpha)))

def sherlock_art():
    """Original: foggy gaslit London night, a gas lamp, and a magnifying glass over a footprint."""
    import random, math
    random.seed(2)
    im = _grad((14, 20, 36), (70, 78, 92), int(H * 0.8))
    im = _blur_layer(im, lambda d: d.ellipse([560, 260, 900, 600], fill=(230, 226, 200, 150)), 60)
    d = ImageDraw.Draw(im, 'RGBA')
    d.ellipse([620, 320, 840, 540], fill=(238, 232, 206, 255))
    ink = (10, 12, 18, 255)
    x = 0
    while x < W:
        w, h = random.randint(70, 150), random.randint(220, 420)
        d.rectangle([x, 1000-h, x+w, 1100], fill=ink)
        for cx in range(x+10, x+w-20, 30):
            if random.random() < .25: d.rectangle([cx, 1000-h+random.randint(20, h-80), cx+12, 1000-h+random.randint(20, h-80)+22], fill=(250, 200, 110, 230))
        if random.random() < .6: d.rectangle([x+w*.3, 1000-h-60, x+w*.3+16, 1000-h], fill=ink)
        x += w - 8
    d.rectangle([0, 1090, W, H], fill=(18, 20, 26, 255))
    for k in range(12):
        y = 1100 + k * 34
        for _ in range(6): xx = random.randint(-100, W); d.line([(xx, y), (xx + random.randint(120, 300), y)], fill=(70, 74, 86, 120), width=3)
    lx = 150
    d.rectangle([lx-8, 640, lx+8, 1110], fill=ink); d.polygon([(lx-30, 640), (lx+30, 640), (lx+22, 540), (lx-22, 540)], fill=(255, 214, 130, 255), outline=ink)
    d.polygon([(lx-34, 540), (lx+34, 540), (lx, 500)], fill=ink)
    im = _blur_layer(im, lambda g: g.ellipse([lx-170, 440, lx+170, 800], fill=(255, 200, 110, 120)), 50)
    d = ImageDraw.Draw(im, 'RGBA')
    # footprint seen through a magnifying glass
    cx, cy, r = 600, 1210, 190
    d.ellipse([cx-r, cy-r, cx+r, cy+r], fill=(120, 110, 90, 255))
    d.ellipse([cx-r+14, cy-r+14, cx+r-14, cy+r-14], fill=(214, 200, 168, 255))
    d.ellipse([cx-40, cy-10, cx+60, cy+120], fill=(110, 90, 66, 255)); d.ellipse([cx-52, cy-90, cx+8, cy-40], fill=(110, 90, 66, 255))
    for ox, oy, rr in ((-10, -118, 14), (18, -112, 12), (42, -100, 11), (60, -80, 10), (72, -52, 9)): d.ellipse([cx+ox-rr, cy+oy-rr, cx+ox+rr, cy+oy+rr], fill=(110, 90, 66, 255))
    d.line([(cx-60, cy-120), (cx-90, cy-150)], fill=(255, 255, 255, 120), width=10)
    a = math.radians(40)
    d.line([(cx + r*math.cos(a), cy + r*math.sin(a)), (cx + (r+260)*math.cos(a), cy + (r+260)*math.sin(a))], fill=(60, 36, 22, 255), width=34)
    d.ellipse([cx-r-14, cy-r-14, cx+r+14, cy+r+14], outline=(150, 118, 60, 255), width=22)
    return im.convert('RGB')

def carol_art():
    """Original: snowy Victorian street at night with glowing windows and a gas lamp."""
    import random, math
    random.seed(12)
    im = _grad((8, 24, 40), (40, 70, 96), int(H * 0.7))
    d = ImageDraw.Draw(im, 'RGBA')
    _flakes(d, 220, 5, 1100)
    ink = (10, 14, 22, 255)
    hz = 1160
    xs = [0, 210, 420, 640, 860, W + 40]
    for i in range(len(xs) - 1):
        x0, x1 = xs[i], xs[i+1]; h = random.randint(520, 760)
        d.rectangle([x0, hz-h, x1, hz], fill=(24, 20, 28, 255))
        d.polygon([(x0-10, hz-h), ((x0+x1)//2, hz-h-110), (x1+10, hz-h)], fill=(22, 26, 40, 255))
        d.polygon([(x0-10, hz-h), ((x0+x1)//2, hz-h-110), (x1+10, hz-h)], outline=(235, 240, 250, 255), width=10)
        d.rectangle([x0+30, hz-h-70, x0+54, hz-h-10], fill=(30, 30, 40, 255))
        for wy in range(hz-h+50, hz-120, 130):
            for wx in range(x0+28, x1-60, 80):
                lit = random.random() < .65
                d.rectangle([wx, wy, wx+44, wy+70], fill=(255, 196, 100, 255) if lit else (30, 40, 56, 255))
                if lit: d.line([(wx+22, wy), (wx+22, wy+70)], fill=(120, 70, 30, 255), width=3)
        d.rectangle([x0+(x1-x0)//2-26, hz-140, x0+(x1-x0)//2+26, hz], fill=(90, 30, 28, 255))
    glow = Image.new('RGBA', im.size, (0, 0, 0, 0)); gd = ImageDraw.Draw(glow)
    for i in range(len(xs) - 1):
        for wy in range(300, 1000, 130): gd.rectangle([xs[i]+10, wy-20, xs[i+1]-10, wy+90], fill=(255, 170, 80, 18))
    im = Image.alpha_composite(im.convert('RGBA'), glow.filter(ImageFilter.GaussianBlur(40)))
    d = ImageDraw.Draw(im, 'RGBA')
    d.rectangle([0, hz, W, H], fill=(214, 224, 238, 255))
    for k in range(40):
        y = hz + k * 10; d.line([(0, y), (W, y)], fill=(180, 194, 214, 60), width=2)
    d.polygon([(380, H), (640, H), (560, hz), (480, hz)], fill=(168, 180, 200, 255))
    lx = 790
    im = _blur_layer(im, lambda g: g.ellipse([lx-230, 640, lx+230, 1100], fill=(255, 205, 120, 130)), 50)
    d = ImageDraw.Draw(im, 'RGBA')
    d.rectangle([lx-8, 820, lx+8, hz+60], fill=ink); d.polygon([(lx-30, 820), (lx+30, 820), (lx+22, 720), (lx-22, 720)], fill=(255, 220, 140, 255), outline=ink)
    d.polygon([(lx-34, 720), (lx+34, 720), (lx, 680)], fill=ink)
    _flakes(d, 120, 9, H, (160, 255))
    return im.convert('RGB')

def treasure_art():
    """Original: aged parchment map of an island with a dotted trail to a red X, compass rose, ship."""
    import random, math
    random.seed(4)
    im = Image.new('RGB', (W, H)); px = im.load()
    for y in range(H):
        for x in range(W):
            e = min(x, W - x, y, H - y) / 260
            e = min(1, e) ** .6
            base = (228, 200, 150)
            px[x, y] = tuple(int(c * (0.45 + 0.55 * e)) for c in base)
    d = ImageDraw.Draw(im, 'RGBA')
    for _ in range(90):
        x, y = random.randint(0, W), random.randint(0, H); r = random.randint(20, 90)
        d.ellipse([x-r, y-r, x+r, y+r], fill=(150, 108, 60, random.randint(10, 26)))
    cx, cy = 500, 800
    pts = []
    for k in range(48):
        a = k * math.tau / 48; rr = 300 + 60 * math.sin(3*a) + 40 * math.sin(5*a + 1)
        pts.append((cx + rr * 1.05 * math.cos(a), cy + rr * .85 * math.sin(a)))
    d.polygon(pts, fill=(206, 182, 120, 255), outline=(74, 48, 24, 255))
    for off, al in ((22, 120), (44, 70)):
        d.polygon([(cx + (x-cx)*(1+off/340), cy + (y-cy)*(1+off/340)) for x, y in pts], outline=(74, 48, 24, al), width=3)
    for k in range(14):
        x, y = cx - 150 + k * 22, cy - 60 - 70 * math.sin(k / 3.2)
        d.polygon([(x-22, y+30), (x, y-34), (x+22, y+30)], fill=(150, 126, 82, 255), outline=(74, 48, 24, 255))
    for x, y in ((380, 920), (610, 880), (300, 760), (680, 700)):
        d.line([(x, y), (x+8, y-60)], fill=(70, 46, 24, 255), width=8)
        for a in range(-2, 3): d.line([(x+8, y-60), (x+8 + 46*math.cos(a*0.55 - 1.2), y-60 + 40*math.sin(a*0.55 - 1.2) + 18)], fill=(40, 90, 50, 255), width=7)
    trail = [(330, 960), (400, 900), (470, 920), (540, 860), (520, 790), (590, 740), (650, 780)]
    for (x0, y0), (x1, y1) in zip(trail, trail[1:]):
        n = int(math.hypot(x1-x0, y1-y0) / 18)
        for i in range(n): d.ellipse([x0+(x1-x0)*i/n-4, y0+(y1-y0)*i/n-4, x0+(x1-x0)*i/n+4, y0+(y1-y0)*i/n+4], fill=(120, 30, 24, 255))
    x, y = 650, 780
    d.line([(x-30, y-30), (x+30, y+30)], fill=(170, 24, 24, 255), width=16); d.line([(x-30, y+30), (x+30, y-30)], fill=(170, 24, 24, 255), width=16)
    for _ in range(10):
        wx, wy = random.randint(90, 330), random.randint(1000, 1360)
        d.arc([wx, wy, wx+70, wy+30], 200, 340, fill=(74, 48, 24, 200), width=4)
    for _ in range(10):
        wx, wy = random.randint(700, 900), random.randint(500, 700)
        d.arc([wx, wy, wx+70, wy+30], 200, 340, fill=(74, 48, 24, 200), width=4)
    # compass rose
    rx, ry = 820, 1230
    for a in range(0, 360, 90):
        t = math.radians(a)
        d.polygon([(rx + 110*math.cos(t), ry + 110*math.sin(t)), (rx + 22*math.cos(t+1.57), ry + 22*math.sin(t+1.57)), (rx + 22*math.cos(t-1.57), ry + 22*math.sin(t-1.57))], fill=(74, 48, 24, 230))
    d.ellipse([rx-124, ry-124, rx+124, ry+124], outline=(74, 48, 24, 255), width=5)
    # ship
    sx, sy = 190, 1180
    d.polygon([(sx-70, sy), (sx+80, sy), (sx+50, sy+40), (sx-50, sy+40)], fill=(74, 48, 24, 255))
    d.line([(sx, sy), (sx, sy-150)], fill=(74, 48, 24, 255), width=7)
    d.polygon([(sx+4, sy-146), (sx+4, sy-30), (sx+70, sy-40)], fill=(236, 224, 190, 255), outline=(74, 48, 24, 255))
    d.polygon([(sx-4, sy-130), (sx-4, sy-40), (sx-56, sy-50)], fill=(236, 224, 190, 255), outline=(74, 48, 24, 255))
    return im

def gatsby_art():
    """Original: art-deco sunburst and skyline over dark water, with a single green light at the end of a dock."""
    import random, math
    random.seed(6)
    im = _grad((6, 12, 30), (18, 30, 56), int(H * 0.7))
    d = ImageDraw.Draw(im, 'RGBA')
    cx, cy = 640, 1010
    for k in range(-14, 15):
        a0 = math.radians(270 + k * 6.2 - 2.6); a1 = math.radians(270 + k * 6.2 + 2.6)
        d.polygon([(cx, cy), (cx + 1700*math.cos(a0), cy + 1700*math.sin(a0)), (cx + 1700*math.cos(a1), cy + 1700*math.sin(a1))], fill=(214, 170, 80, 38 if k % 2 else 70))
    gold = (222, 180, 90, 255)
    for r in (150, 230, 310, 390):
        d.arc([cx-r, cy-r, cx+r, cy+r], 180, 360, fill=gold, width=8)
    ink = (4, 8, 18, 255)
    x = 0
    while x < W:
        w, h = random.randint(50, 120), random.randint(180, 520)
        d.rectangle([x, 1030-h, x+w, 1100], fill=ink)
        d.polygon([(x, 1030-h), (x+w//2, 1030-h-random.choice((0, 30, 60))), (x+w, 1030-h)], fill=ink)
        for wy in range(1030-h+24, 1060, 36):
            for wx in range(x+10, x+w-14, 22):
                if random.random() < .35: d.rectangle([wx, wy, wx+8, wy+14], fill=(250, 214, 130, 230))
        x += w + random.randint(-4, 14)
    d.rectangle([0, 1100, W, H], fill=(8, 18, 36, 255))
    for k in range(34):
        y = 1110 + k * 14
        for _ in range(5):
            xx = random.randint(0, W); d.line([(xx, y), (xx + random.randint(40, 200), y)], fill=(200, 170, 100, random.randint(20, 70) if abs(xx - cx) < 340 else 14), width=3)
    d.polygon([(0, 1290), (560, 1250), (560, 1272), (0, 1330)], fill=(20, 16, 14, 255))
    gx, gy = 556, 1226
    im = _blur_layer(im, lambda g: g.ellipse([gx-130, gy-130, gx+130, gy+130], fill=(60, 255, 150, 150)), 36)
    d = ImageDraw.Draw(im, 'RGBA')
    d.line([(gx, gy+22), (gx, gy-26)], fill=(20, 16, 14, 255), width=8); d.ellipse([gx-14, gy-44, gx+14, gy-16], fill=(150, 255, 200, 255))
    for k in range(5):
        for ox in (-1, 1):
            d.line([(cx + ox*(40 + k*0), 1400 + k*0), (cx + ox*(40 + k*0), 1400)], fill=gold)
    _flakes(d, 70, 8, 700, (80, 200))
    return im.convert('RGB')

def pooh_art():
    """Original: golden-hour oak with a hollow, a swarm of bees, and a honey pot dripping in the grass."""
    import random, math
    random.seed(9)
    im = _grad((250, 214, 150), (150, 170, 90), int(H * 0.75))
    im = _blur_layer(im, lambda d: d.ellipse([560, 80, 1000, 520], fill=(255, 244, 200, 190)), 70)
    d = ImageDraw.Draw(im, 'RGBA')
    for col, base, amp in (((136, 168, 96, 255), 980, 70), ((98, 140, 70, 255), 1060, 50)):
        pts = [(0, H)]
        for x in range(0, W+20, 20): pts.append((x, base - amp * (0.5 + 0.5*math.sin(x/190 + base))))
        pts += [(W, H)]; d.polygon(pts, fill=col)
    bark = (82, 54, 34, 255)
    tx = 330
    d.polygon([(tx-110, 1250), (tx+120, 1250), (tx+60, 900), (tx+40, 560), (tx-30, 560), (tx-60, 900)], fill=bark)
    for k in range(7):
        d.line([(tx-40+k*18, 600), (tx-70+k*30, 1240)], fill=(60, 38, 24, 160), width=4)
    d.ellipse([tx-34, 740, tx+54, 880], fill=(30, 18, 12, 255))
    for bx, by, r in ((tx-30, 540, 190), (tx+120, 500, 170), (tx-170, 600, 150), (tx+40, 420, 160), (tx+230, 620, 130)):
        d.ellipse([bx-r, by-r*.75, bx+r, by+r*.75], fill=(70, 120, 58, 255)); d.ellipse([bx-r*.8, by-r*.6, bx+r*.7, by+r*.5], fill=(92, 144, 70, 255))
    def bee(x, y, a):
        c, sn = math.cos(a), math.sin(a)
        d.ellipse([x-17, y-11, x+17, y+11], fill=(250, 200, 40, 255), outline=(30, 20, 10, 255))
        for k in (-6, 3): d.line([(x+k, y-10), (x+k, y+10)], fill=(30, 20, 10, 255), width=4)
        d.ellipse([x-22, y-34, x-2, y-12], fill=(255, 255, 255, 190)); d.ellipse([x-4, y-34, x+16, y-12], fill=(255, 255, 255, 190))
    for _ in range(26):
        t = random.random() * 6.28; rr = random.uniform(30, 280)
        bx, by = tx + 10 + rr * math.cos(t) * 1.1 + 150, 800 + rr * math.sin(t) * .8
        for k in range(1, 4): d.ellipse([bx-k*34-3, by-3, bx-k*34+3, by+3], fill=(60, 40, 20, 40))
        bee(bx, by, 0)
    # honey pot
    px0, py0 = 720, 1290
    d.polygon([(px0-150, py0-70), (px0+150, py0-70), (px0+190, py0+120), (px0+120, py0+190), (px0-120, py0+190), (px0-190, py0+120)], fill=(150, 80, 40, 255))
    d.ellipse([px0-168, py0-110, px0+168, py0-30], fill=(110, 56, 28, 255)); d.ellipse([px0-150, py0-100, px0+150, py0-44], fill=(236, 160, 30, 255))
    d.polygon([(px0-60, py0-60), (px0-30, py0-60), (px0-34, py0+60), (px0-62, py0+84), (px0-84, py0+56)], fill=(240, 170, 40, 255))
    d.polygon([(px0+60, py0-60), (px0+94, py0-60), (px0+86, py0+20), (px0+66, py0+34)], fill=(240, 170, 40, 255))
    d.line([(px0-120, py0+40), (px0-90, py0+120)], fill=(255, 220, 160, 90), width=14)
    for _ in range(70):
        x, y = random.randint(0, W), random.randint(1240, H); d.line([(x, y), (x + random.randint(-14, 14), y - random.randint(30, 70))], fill=(60, 110, 50, 255), width=4)
    return im.convert('RGB')

def tarzan_art():
    """Original: dense jungle canopy with sunbeams, hanging vines and big leaves. No figures."""
    import random, math
    random.seed(14)
    im = _grad((8, 36, 24), (30, 84, 48), H)
    d = ImageDraw.Draw(im, 'RGBA')
    beams = Image.new('RGBA', im.size, (0, 0, 0, 0)); bd = ImageDraw.Draw(beams)
    for k in range(6):
        x = 100 + k * 170; bd.polygon([(x, 0), (x + 80, 0), (x + 380, H), (x + 160, H)], fill=(255, 240, 160, 34))
    im = Image.alpha_composite(im.convert('RGBA'), beams.filter(ImageFilter.GaussianBlur(24)))
    d = ImageDraw.Draw(im, 'RGBA')
    for x, w, c in ((120, 90, (16, 30, 20)), (420, 70, (20, 40, 26)), (700, 110, (14, 28, 18)), (950, 80, (18, 34, 22))):
        d.polygon([(x-w, H), (x+w, H), (x+w*.5, 0), (x-w*.5, 0)], fill=c + (255,))
        for _ in range(30): yy = random.randint(0, H); d.line([(x-w*.4, yy), (x+w*.4, yy+30)], fill=(10, 20, 12, 120), width=3)
    def vine(x0, y0, length, sway, col):
        pts = [(x0 + sway * math.sin(t / 9) + t * 0.6, y0 + t * length / 60) for t in range(61)]
        d.line(pts, fill=col, width=random.choice((6, 8, 10)))
        for k in range(4, 60, 9): lx, ly = pts[k]; d.polygon([(lx, ly), (lx+36, ly+12), (lx+8, ly+36)], fill=(50, 130, 60, 230))
    for _ in range(18): vine(random.randint(0, W), random.randint(-40, 40), random.randint(500, 1200), random.randint(20, 80), (34, 60, 30, 255))
    def leaf(cx, cy, ln, ang, col):
        pts = []
        for t in range(0, 21):
            f = t / 20; w = math.sin(f * math.pi) * ln * .24
            pts.append((cx + math.cos(ang) * ln * f - math.sin(ang) * w, cy + math.sin(ang) * ln * f + math.cos(ang) * w))
        for t in range(20, -1, -1):
            f = t / 20; w = math.sin(f * math.pi) * ln * .24
            pts.append((cx + math.cos(ang) * ln * f + math.sin(ang) * w, cy + math.sin(ang) * ln * f - math.cos(ang) * w))
        d.polygon(pts, fill=col); d.line([(cx, cy), (cx + math.cos(ang) * ln, cy + math.sin(ang) * ln)], fill=(20, 60, 30, 255), width=4)
    for base_x, base_y, rng_a in ((-30, H + 20, (-1.3, -0.2)), (W + 30, H + 20, (-2.9, -1.8))):
        for _ in range(16): leaf(base_x, base_y, random.randint(500, 900), random.uniform(*rng_a), (random.randint(20, 50), random.randint(90, 150), random.randint(40, 70), 255))
    for _ in range(26): leaf(random.choice((-20, W+20)), random.randint(-20, 500), random.randint(260, 520), random.uniform(.4, 1.2) if random.random() < .5 else random.uniform(1.9, 2.8), (random.randint(20, 50), random.randint(80, 140), random.randint(40, 70), 255))
    mist = Image.new('RGBA', im.size, (0, 0, 0, 0)); md = ImageDraw.Draw(mist)
    for _ in range(20): x, y = random.randint(-200, W), random.randint(H-500, H-100); md.ellipse([x, y, x+random.randint(300, 620), y+random.randint(40, 90)], fill=(200, 230, 200, random.randint(30, 70)))
    im = Image.alpha_composite(im, mist.filter(ImageFilter.GaussianBlur(28)))
    return im.convert('RGB')

def tom_art():
    """Original: whitewashed picket fence at golden hour, paint bucket and brush, river haze behind."""
    import random, math
    random.seed(21)
    im = _grad((250, 190, 110), (120, 60, 40), int(H * .72))
    d = ImageDraw.Draw(im, 'RGBA')
    for r, a in ((260, 60), (170, 90), (90, 140)): d.ellipse([W*.5-r, 520-r, W*.5+r, 520+r], fill=(255, 235, 170, a))
    d.polygon([(0, 780), (300, 740), (620, 770), (1024, 730), (1024, H), (0, H)], fill=(52, 70, 40, 255))
    for x in range(-20, W + 60, 112):
        top = 900 + (x % 3) * 8
        d.polygon([(x, top + 40), (x + 40, top), (x + 80, top + 40), (x + 80, 1380), (x, 1380)], fill=(242, 238, 224, 255))
        d.line([(x + 40, top + 4), (x + 40, 1380)], fill=(210, 204, 186, 255), width=3)
    for y in (1010, 1250): d.rectangle([0, y, W, y + 34], fill=(226, 220, 202, 255))
    d.rectangle([0, 1380, W, H], fill=(70, 96, 52, 255))
    d.polygon([(700, 1380), (790, 1380), (780, 1500), (710, 1500)], fill=(120, 76, 40, 255))
    d.ellipse([700, 1366, 790, 1396], fill=(250, 250, 244, 255)); d.line([(780, 1390), (860, 1230)], fill=(110, 70, 40, 255), width=10)
    d.polygon([(850, 1230), (890, 1226), (874, 1176), (846, 1190)], fill=(230, 214, 160, 255))
    im = _blur_layer(im, lambda dd: [dd.ellipse([x, y, x + 560, y + 120], fill=(255, 210, 150, 50)) for x, y in ((-120, 700), (300, 760), (620, 690), (80, 840), (500, 860))], 30)
    return im.convert('RGB')

def huck_art():
    """Original: raft with a lantern and fishing pole drifting on a wide river at dusk, willows and mist."""
    import random, math
    random.seed(33)
    im = _grad((30, 40, 80), (240, 150, 90), int(H * .55))
    d = ImageDraw.Draw(im, 'RGBA')
    d.ellipse([W*.5-70, 760-70, W*.5+70, 760+70], fill=(255, 226, 160, 255))
    d.rectangle([0, 800, W, H], fill=(24, 42, 58, 255))
    for k in range(40):
        y = 810 + k * 16; d.line([(0, y), (W, y)], fill=(255, 190, 120, max(0, 90 - k * 3)), width=3)
    d.polygon([(0, 790), (260, 760), (520, 800), (1024, 770), (1024, 830), (0, 830)], fill=(14, 28, 30, 255))
    for x0 in (60, 940):
        for _ in range(9):
            sx = x0 + random.randint(-40, 40); d.line([(sx, 700), (sx + random.randint(-110, 110), random.randint(980, 1220))], fill=(18, 44, 34, 255), width=5)
    d.polygon([(330, 1170), (700, 1170), (730, 1210), (300, 1210)], fill=(70, 46, 28, 255))
    for x in range(310, 720, 52): d.line([(x, 1170), (x - 8, 1210)], fill=(40, 26, 16, 255), width=4)
    d.rectangle([420, 1090, 520, 1170], fill=(92, 62, 36, 255)); d.polygon([(410, 1090), (470, 1050), (530, 1090)], fill=(60, 40, 24, 255))
    d.ellipse([616, 1120, 646, 1150], fill=(255, 214, 120, 255)); d.line([(631, 1120), (631, 1170)], fill=(60, 40, 24, 255), width=4)
    d.line([(660, 1168), (820, 1040)], fill=(80, 56, 32, 255), width=5); d.line([(820, 1040), (836, 1120)], fill=(220, 210, 190, 160), width=2)
    mist = Image.new('RGBA', im.size, (0, 0, 0, 0)); md = ImageDraw.Draw(mist)
    for _ in range(14): x, y = random.randint(-200, W), random.randint(840, 1100); md.ellipse([x, y, x + random.randint(300, 700), y + random.randint(40, 90)], fill=(255, 220, 190, random.randint(26, 60)))
    im = Image.alpha_composite(im.convert('RGBA'), mist.filter(ImageFilter.GaussianBlur(26)))
    _flakes(ImageDraw.Draw(im, 'RGBA'), 40, 5, 600, (60, 140))
    return im.convert('RGB')



import os
ONLY=os.environ.get('ONLY')
import os as _os
for c in COVERS:
    if _os.environ.get('ONLY_COVER') and c['out'] != _os.environ['ONLY_COVER']: continue
    if ONLY and c['art'].split('.')[0] not in ONLY.split(','): continue
    im = (tom_art() if c['art']=='tom' else huck_art() if c['art']=='huck' else sherlock_art() if c['art']=='sherlock' else carol_art() if c['art']=='carol' else treasure_art() if c['art']=='treasure' else gatsby_art() if c['art']=='gatsby' else pooh_art() if c['art']=='pooh' else tarzan_art() if c['art']=='tarzan' else alice_art() if c['art']=='alice' else wind_art() if c['art']=='wind' else garden_art() if c['art']=='garden' else grimm_art() if c['art']=='grimm' else carmilla_art() if c['art']=='carmilla' else time_art() if c['art']=='time' else oz_art() if c['art']=='oz' else great_art() if c['art']=='great' else dorian_art() if c['art']=='dorian' else peter_art() if c['art']=='peter' else wuthering_art() if c['art']=='wuthering' else walden_art() if c['art'] is None else Image.open(BOOKS_DIR / ART_SLUG[c['art'].replace('.png','')] / ART_FILE[ART_SLUG[c['art'].replace('.png','')]]).convert('RGB').resize((W, H), Image.LANCZOS))
    two = len(c['top']) == 2
    im = scrim(im, 0, 560) if c.get('bottom') else scrim(im, 440 if (two or c.get('below')) else 300, 260)
    shadow = Image.new('RGBA', im.size, (0, 0, 0, 0))
    for layer, fill in ((shadow, (0, 0, 0, 200)), (None, CREAM)):
        img = layer if layer is not None else Image.new('RGBA', im.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        y = (H - 120 - 20 - 100 * len(c['top']) - 18) if c.get('bottom') else 52
        if c['small']:
            s = draw_spaced(d, c['small'], W / 2, y, 36, 0.28, 760, fill); y += 62
        sz = 124 if not two else (92 if c.get('bottom') else 112)
        for line in c['top']:
            s = draw_spaced(d, line, W / 2, y, sz, 0.1, 900, fill); y += int(s * 1.18)
        if c.get('below'):
            draw_spaced(d, c['below'], W / 2, y + 6, 46, 0.24, 840, fill)
        draw_spaced(d, c['author'], W / 2, H - 120, 58, 0.22, 900, fill)
        if layer is not None:
            shadow = img.filter(ImageFilter.GaussianBlur(6))
        else:
            text = img
    im = Image.alpha_composite(Image.alpha_composite(im, shadow), text).convert('RGB')
    dest = BOOKS_DIR / COVER_SLUG[c['out']]; dest.mkdir(parents=True, exist_ok=True)
    im.save(dest / COVER_FILE[COVER_SLUG[c['out']]], quality=90)
    print('wrote', c['out'])

# Small grid thumbnails (the full covers are ~400 KB each and too heavy for a phone grid)
def make_thumbs():
    import glob, os
    from PIL import Image as _I
    root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'books')
    for f in glob.glob(os.path.join(root, '*', '*-cover-with-words.jpg')):
        im = _I.open(f).convert('RGB'); im.thumbnail((400, 600), _I.LANCZOS)
        im.save(f.replace('-cover-with-words.jpg', '-thumb.jpg'), quality=78, optimize=True, progressive=True)
make_thumbs()
