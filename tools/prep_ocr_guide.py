#!/usr/bin/env python3
"""Prepare a hand-corrected OCR text (tools/ocr/*.txt) for build_books.py.
Usage: python3 tools/prep_ocr_guide.py times-picayune-guide-1918 timespicayune.txt
The two New Orleans guides are not on Project Gutenberg. Their text comes from the archive.org scans
(timespicayunegui00newo, soardsguidebooki00newo) with the OCR errors, picture captions, page headers and
advertisements taken out by hand. In tools/ocr, '# ' starts a chapter and '## ' a small italic title.
A short note about the book's age and attitudes goes first.
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
NOTE_TITLE = 'A Note Before You Start'
NOTES = {
 'times-picayune-guide-1918': [
  "This is a real guide book, the thirteenth edition, printed by the New Orleans newspaper The Times-Picayune in 1918. The streetcars, hotels, docks and restaurants are the ones a visitor would have found that year. The lists of addresses, the index and the advertisements have been left out, and the street car routes have been moved to the end.",
  "It is also a book of its time. It was written for white visitors in a segregated city, it tells the story of the Civil War and Reconstruction from the losing side, and it speaks of Black, Native American, Jewish and Italian people in ways that were wrong then and are wrong now. The words are left as they were printed, so the record stays honest."],
 'soards-guide-1885': [
  "This is a real guide book, published by L. Soards in New Orleans during the World's Exposition of 1884 and 1885. The street car fare was five cents. The advertisements, the lists of officials, churches, clubs and societies, and the tables of house numbers have been left out.",
  "Most of the book is its street guide, which says where nearly every street in the city was. The old pages are hard to read in places, so about twenty streets are missing and a few small details may be off. Many of the names have changed since, so please do not use it to find your hotel."],
}

def read(key):
    return [p.strip() for p in open(f'{HERE}/ocr/{key}.txt', encoding='utf-8').read().split('\n\n') if p.strip()]

def heads(key):
    return [NOTE_TITLE] + [p[2:] for p in read(key) if p.startswith('# ')]

def main(key, dst):
    out = [NOTE_TITLE] + NOTES[key]
    for p in read(key):
        out.append(p[2:] if p.startswith('# ') else '_' + p[3:] + '_' if p.startswith('## ') else p)
    open(dst, 'w', encoding='utf-8').write('*** START\n\n' + '\n\n'.join(out) + '\n\n*** END\n')

if __name__ == '__main__':
    main(*sys.argv[1:3])
