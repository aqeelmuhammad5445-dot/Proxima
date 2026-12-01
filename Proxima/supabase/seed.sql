-- BIEK First Year (Part I), Computer Science under the General Science stream.
-- Chapter records below use the approved STBB textbook contents lists.

INSERT INTO public.boards (name)
VALUES ('BIEK')
ON CONFLICT (name) DO NOTHING;

INSERT INTO public.classes (board_id, name)
SELECT id, 'First Year (Part I)'
FROM public.boards
WHERE name = 'BIEK'
ON CONFLICT (board_id, name) DO NOTHING;

INSERT INTO public.groups (name)
VALUES
  ('General Science'),
  ('Computer Science'),
  ('Pre-Engineering'),
  ('Pre-Medical'),
  ('Commerce')
ON CONFLICT (name) DO NOTHING;

INSERT INTO public.subjects (class_id, name)
SELECT classes.id, subject_names.name
FROM public.classes
JOIN public.boards ON boards.id = classes.board_id
CROSS JOIN (VALUES
  ('English'),
  ('Urdu'),
  ('Islamiat'),
  ('Math'),
  ('Physics'),
  ('Computer')
) AS subject_names(name)
WHERE boards.name = 'BIEK'
  AND classes.name = 'First Year (Part I)'
ON CONFLICT (class_id, name) DO NOTHING;

INSERT INTO public.group_subjects (group_id, subject_id, is_compulsory)
SELECT groups.id, subjects.id,
       subjects.name IN ('English', 'Urdu', 'Islamiat')
FROM public.groups
JOIN public.subjects ON subjects.name IN ('English', 'Urdu', 'Islamiat', 'Math', 'Physics', 'Computer')
JOIN public.classes ON classes.id = subjects.class_id
JOIN public.boards ON boards.id = classes.board_id
WHERE groups.name = 'Computer Science'
  AND boards.name = 'BIEK'
  AND classes.name = 'First Year (Part I)'
ON CONFLICT (group_id, subject_id) DO NOTHING;

-- English: Comprehensive English Book One, STBB, edition Test Edition (approval dated 2022)
INSERT INTO public.chapters (subject_id, number, title)
SELECT subjects.id, chapter_list.number, chapter_list.title
FROM public.subjects
JOIN public.classes ON classes.id = subjects.class_id
JOIN public.boards  ON boards.id  = classes.board_id
CROSS JOIN (VALUES
  (1, 'DEMOCRATIC CITIZENSHIP'),
  (2, 'PRESERVATION OF NATURE'),
  (3, 'MANAGING CHANGE'),
  (4, 'TECHNOLOGY SMART & TECH-SAVVY'),
  (5, 'CIVIC SENSE AND CIVIC ACTIVITIES'),
  (6, 'RESPECTING SELF & OTHERS'),
  (7, 'SELF-GROOMING'),
  (8, 'PLACES OF HISTORICAL/ CULTURAL IMPORTANCE'),
  (9, 'CHOOSING CAREER'),
  (10, 'PRACTICING POSITIVE WORK ETHICS'),
  (11, 'Poem 1: The Character of a Happy Life'),
  (12, 'Poem 2: Don''t Quit'),
  (13, 'Poem 3: Ozymandias'),
  (14, 'Poem 4: Good Timber'),
  (15, 'Poem 5: Lucy Gray'),
  (16, 'Poem 6: The Abbot of Canterbury'),
  (17, 'Poem 7: Surr Khahori'),
  (18, 'Play 1: A Visit to a Small Planet Scene I'),
  (19, 'Play 2: A Visit to a Small Planet Scene II'),
  (20, 'Play 3: A Visit to a Small Planet Scene III')
) AS chapter_list(number, title)
WHERE boards.name = 'BIEK'
  AND classes.name = 'First Year (Part I)'
  AND subjects.name = 'English'
ON CONFLICT (subject_id, number) DO NOTHING;



-- Urdu: گلزارِ اردو (Gulzar-e-Urdu), STBB, based on 2019 Urdu syllabus. Titles verified against contents pp. 8-9.
INSERT INTO public.chapters (subject_id, number, title)
SELECT subjects.id, chapter_list.number, chapter_list.title
FROM public.subjects
JOIN public.classes ON classes.id = subjects.class_id
JOIN public.boards  ON boards.id  = classes.board_id
CROSS JOIN (VALUES
  (1,  'قومی اتفاق'),
  (2,  'زبان گویا'),
  (3,  'فاقے میں روزہ'),
  (4,  'پٹرولیم کی کہانی'),
  (5,  'کچھ ذریعۂ تعلیم کے باب میں'),
  (6,  'سندھی شاعری کے تراجم'),
  (7,  'زیور کا ڈبا'),
  (8,  'بابا نور'),
  (9,  'آبِ حیات'),
  (10, 'میدان جنگ'),
  (11, 'بیگم کی بلی'),
  (12, 'تھر کی نادیہ کہانی'),
  (13, 'ملکہ بلقیس کا محل'),
  (14, 'خواہ مخواہ کی لڑائی'),
  (15, 'مجبوریاں'),
  (16, 'ایک انار و صد بیمار'),
  (17, 'بہ نام میر مہدی مجروح'),
  (18, 'خان محمد نیاز الدین کے نام'),
  (19, 'بہ نام صدیق جاوید'),
  (20, 'حمد'),
  (21, 'نعت'),
  (22, 'رہے نام اللہ کا'),
  (23, 'داستان تیاری میں باغ کی (مثنوی)'),
  (24, 'یارب! چمن نظم کو ۔۔۔ (مرثیہ)'),
  (25, 'چپ کی داد'),
  (26, 'مردِ مسلماں'),
  (27, 'نوائے سروش'),
  (28, 'رباعیات — میر انیس، امجد حیدر آبادی، جوش، صادق دہلوی'),
  (29, 'تن بہ تقدیر'),
  (30, 'مہک'),
  (31, 'سائیڈ ایفیکٹس'),
  (32, 'چاند میری زمیں'),
  (33, 'استغاثہ'),
  (34, 'مشورہ'),
  (35, 'غزلیات — خواجہ میر درد'),
  (36, 'غزلیات — میر تقی میر'),
  (37, 'غزلیات — خواجہ حیدر علی آتش'),
  (38, 'غزلیات — مرزا اسد اللہ خاں غالب'),
  (39, 'غزل — داغ دہلوی'),
  (40, 'غزل — حسرت موہانی'),
  (41, 'غزل — منیر نیازی'),
  (42, 'غزل — احمد فراز'),
  (43, 'غزل — قابل اجمیری'),
  (44, 'پیام لطیف (وائی)')
) AS chapter_list(number, title)
WHERE boards.name = 'BIEK'
  AND classes.name = 'First Year (Part I)'
  AND subjects.name = 'Urdu'
ON CONFLICT (subject_id, number) DO NOTHING;

-- Math: The Textbook of Mathematics for Class 11, STBB, edition 2024 (Test Edition)
INSERT INTO public.chapters (subject_id, number, title)
SELECT subjects.id, chapter_list.number, chapter_list.title
FROM public.subjects
JOIN public.classes ON classes.id = subjects.class_id
JOIN public.boards  ON boards.id  = classes.board_id
CROSS JOIN (VALUES
  (1, 'Complex Numbers'),
  (2, 'Matrices & Determinants'),
  (3, 'Vectors'),
  (4, 'Sequences & Series'),
  (5, 'Miscellaneous Series'),
  (6, 'Permutation, Combination & Probability'),
  (7, 'Mathematical Induction & Binomial Theorem'),
  (8, 'Functions & Graphs'),
  (9, 'Linear Programming (LP)'),
  (10, 'Trigonometric Identities of Sum & Difference of Angles'),
  (11, 'Application of Trigonometry'),
  (12, 'Graphs of Trigonometric & Inverse Trigonometric Functions & Solution of Trigonometric Equations')
) AS chapter_list(number, title)
WHERE boards.name = 'BIEK'
  AND classes.name = 'First Year (Part I)'
  AND subjects.name = 'Math'
ON CONFLICT (subject_id, number) DO NOTHING;

-- Physics: The Textbook of Physics for Class XI, STBB, edition Test Edition (approval dated 2023)
INSERT INTO public.chapters (subject_id, number, title)
SELECT subjects.id, chapter_list.number, chapter_list.title
FROM public.subjects
JOIN public.classes ON classes.id = subjects.class_id
JOIN public.boards  ON boards.id  = classes.board_id
CROSS JOIN (VALUES
  (1, 'Measurements'),
  (2, 'Kinematics'),
  (3, 'Dynamics'),
  (4, 'Rotational and Circular Motion'),
  (5, 'Work, Energy and Power'),
  (6, 'Fluid Statics'),
  (7, 'Fluid Dynamics'),
  (8, 'Electric Fields'),
  (9, 'Capacitors'),
  (10, 'D.C Circuits'),
  (11, 'Oscillations'),
  (12, 'Acoustics'),
  (13, 'Physical Optics'),
  (14, 'Communication')
) AS chapter_list(number, title)
WHERE boards.name = 'BIEK'
  AND classes.name = 'First Year (Part I)'
  AND subjects.name = 'Physics'
ON CONFLICT (subject_id, number) DO NOTHING;

-- Computer: The Textbook of Computer Science, Grade XI, STBB, Test Edition (2026)
INSERT INTO public.chapters (subject_id, number, title)
SELECT subjects.id, chapter_list.number, chapter_list.title
FROM public.subjects
JOIN public.classes ON classes.id = subjects.class_id
JOIN public.boards  ON boards.id  = classes.board_id
CROSS JOIN (VALUES
  (1, 'Computer Systems'),
  (2, 'Computational Thinking & Algorithm'),
  (3, 'Programming Fundamentals'),
  (4, 'Data and Analysis'),
  (5, 'Application and Impacts of Computing'),
  (6, 'Digital Literacy')
) AS chapter_list(number, title)
WHERE boards.name = 'BIEK'
  AND classes.name = 'First Year (Part I)'
  AND subjects.name = 'Computer'
ON CONFLICT (subject_id, number) DO NOTHING;

-- English topics: Comprehensive English Book One, STBB, contents pages. Multi-line contents entries are joined with "; ".
INSERT INTO public.topics (chapter_id, number, section, title, position)
SELECT chapters.id, topic_list.number, topic_list.section, topic_list.title, topic_list.position
FROM public.chapters
JOIN public.subjects ON subjects.id = chapters.subject_id
JOIN public.classes  ON classes.id  = subjects.class_id
JOIN public.boards   ON boards.id   = classes.board_id
JOIN (VALUES
  (1, '1.1', 'Reading Comprehension', 'Quaid on 11th August, 1947', 1),
  (1, '1.2', 'Writing', 'Essay Writing; Variety of pre-writing Strategies', 2),
  (1, '1.3', 'Oral Communication', 'Introduce self and topic of presentation', 3),
  (1, '1.4', 'Grammar', 'Use of Colon (Advanced Usage); Transitive and Intransitive Verbs', 4),
  (2, '2.1', 'Reading Comprehension', 'Once More to the Lake', 1),
  (2, '2.2', 'Writing', 'Expository Composition showing comparison and contrast', 2),
  (2, '2.3', 'Oral Communication', 'Sharing information and ideas', 3),
  (2, '2.4', 'Grammar', 'Use Semicolon; Regular and Irregular Verbs', 4),
  (3, '3.1', 'Reading Comprehension', 'The Necklace', 1),
  (3, '3.2', 'Writing', 'Narrative Incident', 2),
  (3, '3.3', 'Oral Communication', 'Acknowledging Other''s Contribution', 3),
  (3, '3.4', 'Grammar', 'Pronoun-Antecedent Agreement; Use of Comma', 4),
  (4, '4.1', 'Reading Comprehension', 'Technological Revolution', 1),
  (4, '4.2', 'Writing', 'Precis writing', 2),
  (4, '4.3', 'Oral Communication', 'Present and explain one''s point of view clearly.', 3),
  (4, '4.4', 'Grammar', 'Use of prepositions; Prefixes and suffixes', 4),
  (5, '5.1', 'Reading Comprehension', 'My Bank Account', 1),
  (5, '5.2', 'Writing', 'Business letter', 2),
  (5, '5.3', 'Oral Communication', 'Polite Form to Negotiate and Reach Consensus', 3),
  (5, '5.4', 'Grammar', 'Degrees of Adjective; Modal Verbs (Revision)', 4),
  (6, '6.1', 'Reading Comprehension', 'Self-reliance', 1),
  (6, '6.2', 'Writing', 'Editing', 2),
  (6, '6.3', 'Oral Communication', 'Presentation Skills', 3),
  (6, '6.4', 'Grammar', 'Positioning Adverbs', 4),
  (7, '7.1', 'Reading Comprehension', 'Struggle for an Education', 1),
  (7, '7.2', 'Writing', 'Formal email', 2),
  (7, '7.3', 'Oral Communication', 'Effective Presentation', 3),
  (7, '7.4', 'Grammar', 'Types of Sentence by Structure', 4),
  (8, '8.1', 'Reading Comprehension', 'A Voyage to the City of Lions', 1),
  (8, '8.2', 'Writing', 'Report Writing', 2),
  (8, '8.3', 'Oral Communication', 'Presentation Evaluation', 3),
  (8, '8.4', 'Grammar', 'Direct and Indirect Speech; Deduce the meaning of unfamiliar/new words', 4),
  (9, '9.1', 'Reading Comprehension', 'Choosing Career', 1),
  (9, '9.2', 'Writing', 'Understanding Job Advertisement; Resume; Covering Letter', 2),
  (9, '9.3', 'Oral Communication', 'Job Interview', 3),
  (9, '9.4', 'Grammar', 'Conditional Sentences Type-II; Use square brackets; Use a thesaurus', 4),
  (10, '10.1', 'Reading Comprehension', 'Pearls of Wisdom', 1),
  (10, '10.2', 'Writing', 'Proofreading', 2),
  (10, '10.3', 'Oral Communication', 'Listen carefully and respond accordingly', 3),
  (10, '10.4', 'Grammar', 'Active Voice and Passive Voice; Use correct vocabulary', 4)
) AS topic_list(chapter_number, number, section, title, position)
  ON topic_list.chapter_number = chapters.number
WHERE boards.name = 'BIEK'
  AND classes.name = 'First Year (Part I)'
  AND subjects.name = 'English'
ON CONFLICT (chapter_id, number) DO NOTHING;
