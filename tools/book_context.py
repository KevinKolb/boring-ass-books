"""Short 'what was going on in the world' notes for each book's title page.
Each entry: (label, [(place, text), ...]) pairs, one for when the book was published and one for when it is set."""

CONTEXT = {
 'Pride and Prejudice': [
  ('Published 1813', [('England', 'The Prince Regent was ruling for the ailing George III, and Britain was still at war with Napoleon.'),
                      ('United States', 'The War of 1812 was under way, with the Battle of Lake Erie in September.')]),
  ('Set around 1811–12 (Austen never names the year; scholars place it here)', [('England', 'Luddites were smashing textile machinery, and Prime Minister Spencer Perceval was assassinated in May 1812.'),
                               ('United States', 'Settlers fought at Tippecanoe, the New Madrid earthquakes shook the Mississippi Valley, and war on Britain was declared in June 1812.')]),
 ],
 'Frankenstein': [
  ('Published 1818', [('Britain', 'The country was in a hard slump after Waterloo, and protest was met with repression: habeas corpus had been suspended the year before.'),
                      ('United States', 'James Monroe was president in the so-called Era of Good Feelings, and Illinois became a state in December.')]),
  ('Set in the 1790s (Walton’s letters are dated only “17—”)', [('Europe', 'Revolutionary France went to war with its neighbors, and the Terror followed in 1793–94.'),
                        ('United States', 'George Washington was president, the Bill of Rights was ratified in 1791, and the cotton gin was invented in 1793.')]),
 ],
 'Dracula': [
  ('Published 1897', [('England', 'Queen Victoria celebrated her Diamond Jubilee in June, with the empire at its height.'),
                      ('United States', 'William McKinley took office in March, and news of gold in the Klondike set off a rush north that summer.')]),
  ('Set in 1893 (May to November; an epilogue follows seven years later)', [('England', 'The House of Lords threw out Irish Home Rule in 1893, and the Independent Labour Party was founded.'),
                              ('United States', 'The Panic of 1893 set off a deep depression, while Chicago hosted the World’s Columbian Exposition.')]),
 ],
 'Moby-Dick': [
  ('Published 1851', [('United States', 'The Compromise of 1850 had made the Fugitive Slave Act law, the California gold rush was pulling in hundreds of thousands of people, and Uncle Tom’s Cabin began appearing in serial form that June.')]),
  ('Set in the 1840s (no year is named; probably early in the decade)', [('United States', 'American whaling was booming out of Nantucket and New Bedford, John Tyler became president after William Henry Harrison died in 1841, and the country was arguing over Texas.')]),
 ],
 'The Strange Case of Dr Jekyll and Mr Hyde': [
  ('Published 1886', [('England', 'Unemployed crowds rioted in the West End in February, and Gladstone’s first Irish Home Rule bill was defeated in June.'),
                      ('United States', 'A bomb went off at the Haymarket rally in Chicago in May, and the Statue of Liberty was dedicated in October.')]),
  ('Set in London, year never named (written 1885)', [('', 'The story gives only “18—”. It plays out in Stevenson’s own day, so the same 1880s news applies.')]),
 ],
 'Walden': [
  ('Published 1854', [('United States', 'The Kansas–Nebraska Act reopened the fight over slavery in the territories, the Republican Party was founded that summer, and Commodore Perry’s treaty opened Japan to American trade.')]),
  ('Set 1845–47', [('United States', 'Texas was annexed, war with Mexico began in 1846, and Thoreau spent a night in jail that year for refusing to pay a poll tax.')]),
 ],
 'Wuthering Heights': [
  ('Published 1847', [('England', 'The Irish famine was at its worst, and Parliament passed the Ten Hours Act limiting factory hours for women and young people.'),
                      ('United States', 'Winfield Scott’s army took Mexico City in September, and Mormon pioneers reached the Salt Lake Valley in July.')]),
  ('Set 1801 (the story reaches back to 1771)', [('England', 'The Act of Union joined Ireland to Great Britain on January 1, and the first national census was taken.'),
                                                  ('United States', 'Thomas Jefferson was inaugurated in March, the first president sworn in at Washington.')]),
 ],
 'Peter Pan': [
  ('Published 1911', [('England', 'George V was crowned in June, the Parliament Act curbed the House of Lords, and the suffragettes kept up their campaign.'),
                      ('United States', 'The Triangle Shirtwaist factory fire killed 146 workers in New York in March, and the Supreme Court ordered Standard Oil broken up in May.')]),
  ('Set in Edwardian London, year never named (play first staged 1904)', [('', 'The book never gives a year. It plays out in the Britain of its own time, with gas lamps, nurses and top hats.')]),
 ],
 'Great Expectations': [
  ('Published 1861', [('England', 'Prince Albert died in December, sending Queen Victoria into long mourning, and Britain declared neutrality as war broke out in America.'),
                      ('United States', 'Lincoln was inaugurated in March, Fort Sumter fell in April, and the Civil War began.')]),
  ('Set from Christmas Eve 1812 to about 1840', [('England', 'Britain was at war with Napoleon, Luddites were rioting, and Prime Minister Spencer Perceval was assassinated in May 1812.'),
                            ('United States', 'Congress declared war on Britain in June 1812.')]),
 ],
 'The Picture of Dorian Gray': [
  ('Published 1890–91', [('England', 'Parnell’s career collapsed after the O’Shea divorce case, and London’s first deep electric underground railway opened in December 1890.'),
                             ('United States', 'The Sherman Antitrust Act became law in July, and the Wounded Knee massacre came in December.')]),
  ('Set in London around 1890 (no year named)', [('', 'The story plays out in Wilde’s own day, so the news above applies to it too.')]),
 ],
 'The Wonderful Wizard of Oz': [
  ('Published 1900', [('United States', 'William McKinley won re-election over William Jennings Bryan in November, and a hurricane destroyed much of Galveston, Texas, in September.')]),
  ('Set in Kansas, year never named', [('United States', 'Baum drew on the drought-struck, debt-ridden Great Plains of the 1890s, when farmers were organizing in the Populist movement.')]),
 ],
 'Carmilla': [
  ('Published 1871–72', [('Ireland / Britain', 'The Church of Ireland was disestablished on 1 January 1871, ending its status as the official church, and the Ballot Act of 1872 introduced the secret ballot.'),
                         ('United States', 'The Great Chicago Fire burned in October 1871, and Yellowstone became the first national park in March 1872.')]),
  ('Set in Styria (Austria), year never named', [('Austria', 'The story takes place in a remote castle in the Habsburg lands, a sprawling empire where Balkan vampire folklore was still told as local fact.'),
                                                  ('', 'The year is never given, so it could be any point in the 1800s, a generation or two before Le Fanu wrote it.')]),
 ],
 'The Time Machine': [
  ('Published 1895', [('England', 'Oscar Wilde’s trials played out in April and May, and Lord Salisbury’s Conservatives won the general election in July.'),
                      ('United States', 'The Supreme Court struck down the federal income tax in May, and the country was still working through the Panic of 1893.')]),
  ('Set in Victorian London, year never named', [('England', 'The dinner-party scenes play out in Wells’s own day, so the news above applies to them too. The far-future scenes jump to the year 802,701.')]),
 ],
 'Alice’s Adventures in Wonderland': [
  ('Published 1865', [('England', 'Lord Palmerston died in October, and William Booth founded the group that became the Salvation Army, while Joseph Lister performed his first antiseptic surgery in August.'),
                      ('United States', 'Lee surrendered at Appomattox in April, Lincoln was assassinated days later, and the Thirteenth Amendment ending slavery was ratified in December.')]),
  ('Set in Victorian England, year never named (first told on a boat trip, 4 July 1862)', [('England', 'Cotton mills in Lancashire were starving for lack of American cotton, and the International Exhibition opened in London.'),
                      ('United States', 'The Civil War raged: Antietam was fought in September and Lincoln announced the Emancipation Proclamation soon after.')]),
 ],
 'The Wind in the Willows': [
  ('Published 1908', [('England', 'H. H. Asquith became Prime Minister in April, and London hosted the Summer Olympics.'),
                      ('United States', 'Ford began selling the Model T in October, and William Howard Taft won the presidency in November.')]),
  ('Set in the English countryside, year never named', [('England', 'Motor-cars were a noisy new danger on country roads, which is the whole joke behind Mr. Toad. The story plays out in Grahame’s own Edwardian day.')]),
 ],
 'The Secret Garden': [
  ('Published 1911', [('England', 'George V was crowned in June, and Parliament curbed the House of Lords’ veto with the Parliament Act in August.'),
                      ('United States', 'A fire at the Triangle Shirtwaist factory in New York killed 146 workers in March, and the Supreme Court ordered Standard Oil broken up in May.')]),
  ('Set in British India and Yorkshire, year never named', [('England', 'The story belongs to the Edwardian years of the 1900s, when families like Mary’s lived in India for the Empire and sent their children home.'),
                      ('India', 'Britain ruled the subcontinent, and cholera outbreaks like the one that opens the book were a regular danger.')]),
 ],
 'Grimms’ Fairy Tales': [
  ('First published 1812–15', [('Germany', 'Napoleon’s armies occupied much of the German lands, and the Grimms gathered these old tales while the old order was falling apart.'),
                      ('United States', 'Congress declared war on Britain in June 1812, starting the War of 1812.')]),
  ('Set long ago in the forests of Germany, no year named', [('', 'These are folk tales passed down by word of mouth for centuries, so they come with no year. Think woodcutters, castles and very large forests.')]),
 ],
 'The Adventures of Sherlock Holmes': [
  ('Published 1892', [('England', 'Gladstone returned as Prime Minister for the fourth time in August, and Tennyson died in October.'),
                      ('United States', 'Ellis Island opened to immigrants on 1 January, the Homestead steel strike turned violent in July, and Grover Cleveland won back the presidency in November.')]),
  ('Set in Victorian London, mostly the late 1880s and early 1890s', [('England', 'Queen Victoria celebrated her Golden Jubilee in 1887, and the Whitechapel murders of 1888 had the whole city on edge.'),
                      ('United States', 'The Statue of Liberty was dedicated in 1886, and the Great Blizzard of 1888 buried the Northeast.')]),
 ],
 'A Christmas Carol': [
  ('Published 1843', [('England', 'Workhouses and child labour were part of daily life, and the first commercial Christmas card was sold in London that year.'),
                      ('United States', 'Thousands of settlers set out on the Oregon Trail, and Congress funded Samuel Morse’s first telegraph line in March.')]),
  ('Set on Christmas Eve in London, year never named', [('England', 'The story plays out in Dickens’s own day, the hungry 1840s, so the news above applies to it too.')]),
 ],
 'Treasure Island': [
  ('Published 1883', [('England', 'Krakatoa erupted in August and tinted sunsets red across the world for months, and Parliament passed the Corrupt Practices Act.'),
                      ('United States', 'The Brooklyn Bridge opened in May, and the railroads introduced standard time zones in November.')]),
  ('Set in the mid-1700s (the year is given only as 17—)', [('England', 'Britain was a great naval power, with the Seven Years’ War against France beginning in 1756.'),
                      ('United States', 'The thirteen colonies were still under British rule, and Benjamin Franklin was experimenting with electricity.')]),
 ],
 'The Great Gatsby': [
  ('Published 1925', [('United States', 'Calvin Coolidge was inaugurated in March, Prohibition was still the law, and the Scopes trial over teaching evolution made headlines in July.')]),
  ('Set in New York in the summer of 1922', [('United States', 'Warren Harding was president, Prohibition kept bootleggers busy, and the Lincoln Memorial was dedicated in May.')]),
 ],
 'Winnie-the-Pooh': [
  ('Published 1926', [('England', 'The General Strike shut down Britain for nine days in May.'),
                      ('United States', 'Gertrude Ederle became the first woman to swim the English Channel in August, and Houdini died on Halloween.')]),
  ('Set in an English forest, year never named', [('England', 'The stories belong to Milne’s own 1920s, in a countryside where the biggest news is a missing tail or an upcoming birthday.')]),
 ],
 'Tarzan of the Apes': [
  ('Published 1912', [('England', 'The Titanic sank in April, and suffragettes were smashing shop windows in London.'),
                      ('United States', 'Woodrow Wilson won the presidency in November, and New Mexico and Arizona became states.')]),
  ('Set in 1888, on the African coast and in England', [('Africa', 'European powers were carving up the continent into colonies after the Berlin Conference of 1884–85.'),
                      ('United States', 'The Great Blizzard hit the Northeast in March, and Benjamin Harrison won the presidency in November.')]),
 ],
 'The Adventures of Tom Sawyer': [
  ('Published 1876', [('United States', 'The country was celebrating its centennial, and Alexander Graham Bell patented the telephone in March.'),
                      ('England', 'Parliament passed the act that made Queen Victoria Empress of India.')]),
  ('Set in the 1840s, in a small Mississippi River town', [('United States', 'The nation was pushing westward, and the Mexican–American War began in 1846.'),
                      ('Missouri', 'Steamboats ruled the river, and Missouri was a slave state.')]),
 ],
 'Adventures of Huckleberry Finn': [
  ('Published 1884 and 1885', [('England', 'The first edition came out in London in December 1884.'),
                      ('United States', 'Grover Cleveland won the presidency in November 1884, and the American edition followed in February 1885.')]),
  ('Set in the 1840s, along the Mississippi River', [('United States', 'Slavery was legal in Missouri, where the story begins, and the river was the nation’s main highway.'),
                      ('Missouri', 'Towns along the river lived by steamboat traffic and trade.')]),
 ],
 'Meditations': [
  ('Written around AD 170–180', [('Roman Empire', 'Marcus spent much of these years on the Danube frontier fighting the Marcomanni and Quadi, while the Antonine Plague swept through the empire.'),
                      ('China', 'Chinese records describe an embassy from the Roman emperor reaching the Han court in 166.')]),
 ],
 'Through the Looking-Glass': [
  ('Published December 1871', [('England', 'Queen Victoria was on the throne and William Gladstone was prime minister.'),
                      ('United States', 'The Great Chicago Fire burned much of the city in October 1871.')]),
  ('Set on a snowy November afternoon', [('', 'Alice climbs through the mirror from her sitting room, the same house as the first book but a different dream.')]),
 ],
 'Pinocchio': [
  ('Published 1881–83', [('Italy', 'Umberto I was king of a country only twenty years old, and the story ran as a serial in a children’s newspaper before it became a book.'),
                      ('United States', 'President Garfield was shot in 1881, and the Brooklyn Bridge opened in 1883.')]),
  ('Set in Tuscany, year never named', [('', 'The story moves between a village, a seaside, and a few places that are harder to find on a map.')]),
 ],
 'Struwwelpeter': [
  ('Published 1845', [('Germany', 'The country was still a loose group of states, three years before the revolutions of 1848. The author was a Frankfurt doctor who first made the book as a Christmas present for his young son.'),
                      ('United States', 'Texas joined the Union in 1845.')]),
  ('No setting', [('', 'Ten short cautionary rhymes, each about a child who ignores a rule and pays for it.')]),
 ],
 'Don Quixote': [
  ('Published 1605 and 1615', [('Spain', 'Philip III was king, and between the two parts the Moriscos were expelled from the country, starting in 1609.'),
                      ('England', 'Guy Fawkes and his fellow plotters tried to blow up Parliament in November 1605.')]),
  ('Set in Spain, year never named', [('', 'The story plays out in Cervantes’s own day, among villages and inns in La Mancha.')]),
 ],
 'Around the World in 80 Days': [
  ('Published 1872–73', [('France', 'Adolphe Thiers was president of the young Third Republic, and the newspaper Le Temps ran the story as a serial from November 1872.'),
                      ('United States', 'Ulysses S. Grant won re-election in November 1872, and the Mary Celeste was found drifting in the Atlantic in December.')]),
  ('Set October to December 1872', [('World', 'The Suez Canal and the American transcontinental railroad had both opened in 1869, which is what makes the trip possible.')]),
 ],
 'The Count of Monte Cristo': [
  ('Published 1844–46', [('France', 'Louis-Philippe was king, and the story ran as a serial in the newspaper Journal des Débats.'),
                      ('United States', 'Samuel Morse sent the first telegraph message from Washington to Baltimore in May 1844, and James K. Polk won the presidency that November.')]),
  ('Set 1815–1838', [('France', 'Napoleon escaped from Elba in February 1815 and lost at Waterloo that June. The story opens just days before he lands in France.'),
                      ('United States', 'The Cherokee were forced from their homes on the Trail of Tears in 1838.')]),
 ],
 'Crime and Punishment': [
  ('Published 1866', [('Russia', 'A would-be assassin fired at Tsar Alexander II in St Petersburg in April, and the novel ran in The Russian Messenger through the year.'),
                      ('United States', 'Congress passed the Civil Rights Act over Andrew Johnson’s veto, and the transatlantic telegraph cable was completed in July.')]),
  ('Set in St Petersburg in summer, year never named (usually placed in the mid-1860s)', [('Russia', 'Serfdom had been abolished in 1861, and the capital was filling with people looking for work.')]),
 ],
 'The War of the Worlds': [
  ('Published 1897 (serial) and 1898 (book)', [('United Kingdom', 'Queen Victoria celebrated her Diamond Jubilee in June 1897, with the British Empire at its widest reach. The story first ran in Pearson’s Magazine that spring and summer.'),
                      ('United States', 'William McKinley was inaugurated in March 1897, and the Klondike gold rush began that summer.')]),
  ('Set in Surrey and London, around the turn of the century', [('United Kingdom', 'Surrey was a quiet commuter belt, and the story turns an empire’s confidence into a question about being on the receiving end of invasion.')]),
 ],
 'The Invisible Man': [
  ('Published 1897', [('United Kingdom', 'Queen Victoria’s Diamond Jubilee was held in June, and the story first ran in Pearson’s Weekly earlier in the year.'),
                      ('United States', 'William McKinley took office in March, and the first Boston Marathon was run in April.')]),
  ('Set in a Sussex village in a snowy February', [('United Kingdom', 'Röntgen had announced X-rays only two years earlier, so the idea of light passing through matter was still brand new.')]),
 ],
 'The Island of Doctor Moreau': [
  ('Published 1896', [('United Kingdom', 'The debate over experiments on live animals, vivisection, was loud and public, and Charles Darwin’s ideas were still being fought over.'),
                      ('United States', 'The Supreme Court ruled in Plessy v. Ferguson in May, and the first modern Olympic Games opened in Athens in April.')]),
  ('Set 1887 to 1888, on a Pacific island', [('World', 'The story opens with a shipwreck survivor in the South Pacific, a region that European powers were still dividing among themselves.')]),
 ],
 'Twenty Thousand Leagues Under the Sea': [
  ('Published 1869–70', [('France', 'Napoleon III ruled the Second Empire, and the novel ran as a serial in Pierre-Jules Hetzel’s magazine from 1869.'),
                      ('United States', 'The first transcontinental railroad was completed in May 1869, the same year the Suez Canal opened.')]),
  ('Set 1867 to 1868', [('World', 'Sailors reported a mysterious sea monster, which frames the opening, and navies were just starting to build steam-powered armored ships.')]),
 ],
 'Flatland': [
  ('Published 1884', [('United Kingdom', 'The Third Reform Act extended the vote to many more working men, and the first volume of the Oxford English Dictionary appeared in 1884.'),
                      ('United States', 'Grover Cleveland won the presidency that November, and the Washington Monument was completed that year.')]),
  ('Set in a two-dimensional world', [('United Kingdom', 'Abbott, a schoolmaster, used it to poke at Victorian class and the rigid rules about the place of women.')]),
 ],
 'Second Variety and Other Stories': [
  ('Published 1952–54', [('United States', 'The Korean War ended in July 1953, the Soviet Union tested a hydrogen bomb that August, and schools were drilling children to duck and cover. Dick sold these stories to pulp magazines such as Planet Stories, Galaxy and If.'),
                      ('Soviet Union', 'Stalin died in March 1953, and the arms race he left behind is the backdrop to stories like Second Variety and The Defenders.')]),
  ('Set in the future', [('World', 'Most of them imagine a war that has already gone wrong: radiation, robots, ruined cities and people who are no longer sure who the enemy is.')]),
 ],
 'War and Peace': [
  ('Published 1865–69', [('Russia', 'Serfdom had been abolished in 1861, and Tolstoy wrote the book on his estate at Yasnaya Polyana while the country argued about what its past meant.'),
                      ('United States', 'The Civil War ended in 1865, Lincoln was assassinated, and the first transcontinental railroad was finished in 1869.')]),
  ('Set 1805–20', [('Europe', 'Napoleon crowned himself emperor in 1804, beat Austria and Russia at Austerlitz, and marched on Moscow in 1812. The book follows five aristocratic families through all of it.')]),
 ],
 "Gulliver's Travels": [
  ('Published 1726', [('Great Britain', 'Robert Walpole was running the government, the South Sea Bubble had burst six years earlier, and Swift, an Irish clergyman, was disgusted with all of it.'),
                      ('United States', 'There was no United States yet. The thirteen colonies were British, and Benjamin Franklin was a twenty-year-old printer in Philadelphia.')]),
  ('Set 1699–1715', [('World', 'Gulliver sails from England to made-up lands in the South Seas, the Pacific and beyond Japan. Each voyage mocks a real habit of European politics, science or war.')]),
 ],
 'Les Misérables': [
  ('Published 1862', [('France', 'Napoleon III ruled, Hugo was in exile on the island of Guernsey for opposing him, and Paris was being torn up and rebuilt by Baron Haussmann.'),
                      ('United States', 'The Civil War was in its second year, and Lincoln would issue the Emancipation Proclamation that September.')]),
  ('Set 1815–32', [('France', 'The story runs from just after Waterloo through the Bourbon restoration to the failed Paris uprising of June 1832, with Jean Valjean on the run the whole way.')]),
 ],
 'The Scarlet Letter': [
  ('Published 1850', [('United States', 'Congress passed the Compromise of 1850, including the Fugitive Slave Act, and Hawthorne wrote the book in Salem after losing his job at the Custom-House.'),
                      ('Britain', 'Victoria had been queen for thirteen years, and the Great Exhibition in London was a year away.')]),
  ('Set 1642–49', [('Massachusetts', 'Boston was a small Puritan colony run by magistrates and ministers, with John Winthrop as governor until his death in 1649.'),
                   ('England', 'The Civil War between King and Parliament was under way, and Charles I was executed in January 1649.')]),
 ],
 'Heidi': [('Published 1880–81', [('Switzerland', 'The Gotthard rail tunnel under the Alps was broken through in 1880 and opened in 1882, linking Swiss valleys to the rest of Europe.'), ('United States', 'James Garfield was elected president in 1880 and was shot in July 1881; he died that September.')]), ('Setting, year never named', [('', 'The book gives no date. It moves between the Swiss village of Dörfli, a hut on the Alm above it, and a grand house in Frankfurt.')])],
 'Anne of Green Gables': [('Published 1908', [('Canada', 'Wilfrid Laurier was prime minister, and Alberta and Saskatchewan had become provinces three years earlier.'), ('United States', 'Ford introduced the Model T in October, and William Howard Taft won the presidency in November.')]), ('Setting, year never named', [('', 'The book gives no date. It follows Anne from eleven to about sixteen, in the fictional village of Avonlea on Prince Edward Island, with a year at Queen’s Academy in Charlottetown.')])],
 'Jane Eyre': [('Published 1847', [('Britain', 'Parliament passed the Ten Hours Act limiting work in textile mills, and the Irish famine was at its worst.'), ('United States', 'The war with Mexico was under way, and Mormon pioneers reached the Salt Lake Valley in July.')]), ('Setting, year never named', [('', 'The book gives no year. It plays out in northern England, with stagecoaches, charity schools and country houses lit by candles.')])],
 'Robinson Crusoe': [('Published 1719', [('England', 'George I was king, and a small Spanish-backed Jacobite rising was put down at Glenshiel in June.'), ('Caribbean', 'Pirates still raided the sea lanes, though Blackbeard had been killed the year before.')]), ('Set 1651–87 (shipwrecked 1659, rescued 1686)', [('England', 'Oliver Cromwell died in 1658, Charles II was restored in 1660, and James II was king when Crusoe came home.'), ('Americas', 'Brazil was a Portuguese colony of sugar plantations, and English colonies were growing along the Atlantic coast.')])],
 'The Jungle Book': [('Published 1894', [('Britain', 'Gladstone retired as prime minister in March, and Lord Rosebery took his place.'), ('United States', 'The Pullman Strike halted the railroads in the summer, and troops were sent to Chicago.')]), ('Set in British India, year never named', [('India', 'Queen Victoria was Empress of India. Seeonee is in the central provinces, and the last story is set at a British army camp where the Viceroy and the Amir of Afghanistan review the troops.')])],
 'The Autobiography of Benjamin Franklin': [('Written 1771\u201390', [('Britain', 'Franklin began it in 1771 at a country house while living in London as an agent for American colonies.'), ('United States', 'The Revolution began in 1775, the Declaration of Independence was signed in 1776, and the Constitution was written in 1787. Franklin died in 1790.')]), ('Covers 1706\u20131757', [('Boston and Philadelphia', 'The story follows his life from his birth in Boston to the year he sailed to England on the colony\u2019s business.')])],
 'The Science of Getting Rich': [('Published 1910', [('Britain', 'Edward VII died in May, and his son became George V.'), ('United States', 'The Boy Scouts of America was founded in February.')])],
 'The Art of War': [('Traditionally about 500 BC', [('China', 'It is dated to the Spring and Autumn period, when China was split into rival states that fought one another constantly.')]), ('Translated 1910', [('Britain', 'Lionel Giles, a curator at the British Museum, published this translation in 1910.')])],
 'The Prince': [('Written 1513, published 1532', [('Italy', 'The Medici had returned to rule Florence in 1512, and Machiavelli lost his government post. He wrote the book soon after and died in 1527, five years before it was printed.'), ('Britain', 'In 1532 Thomas More resigned as Lord Chancellor of England rather than support Henry VIII\u2019s break with Rome.')])],
 'The Art of Public Speaking': [('Published 1915', [('Britain and the sea', 'The liner Lusitania was sunk by a German submarine in May.'), ('United States', 'The Panama\u2013Pacific Exposition opened in San Francisco in February.')])],
 'The Interpretation of Dreams': [('Published 1899, dated 1900', [('Britain', 'The Boer War had begun in October 1899.'), ('United States', 'William McKinley was re-elected president in November 1900.')]), ('Translated 1913', [('United States', 'A. A. Brill\u2019s translation appeared from Macmillan in New York, the first in English.')])],
 'The Crowd': [('Published 1895', [('France', 'The Lumi\u00e8re brothers held the first public paid film screening in Paris in December.'), ('Britain', 'Oscar Wilde was convicted in May and sent to prison.')]), ('Written in Paris', [('France', 'Le Bon was writing a little over a century after the Revolution, and many of his examples come from it and from the Paris Commune.')])],
 'The Odyssey': [('Composed around 700 BC', [('Greece', 'Greek city-states were founding colonies around the Mediterranean, and the Greek alphabet, borrowed from the Phoenicians, was newly in use.')]), ('Translated 1900', [('Britain', 'Samuel Butler, best known for the novel Erewhon, published this prose translation in 1900, the year the Labour Party was founded.')])],
}
