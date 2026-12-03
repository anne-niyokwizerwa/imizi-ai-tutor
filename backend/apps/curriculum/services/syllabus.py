"""Verified REB 2020 Senior 4 Mathematics Student's Book structure and syllabus mapping.

Page ranges are mapped strictly from the Table of Contents and unit boundaries
observed in the uploaded REB Mathematics Senior 4 Student's Book (332 PDF pages,
book pages i-v and 1-323; PDF page = book page + 8 for numbered units 1-323).
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class TopicSpec:
    code: str
    title: str
    order: int
    book_page_start: int
    book_page_end: int


@dataclass(frozen=True)
class ChapterSpec:
    number: int
    reb_unit_number: int
    title: str
    slug: str
    book_page_start: int
    book_page_end: int
    pdf_page_start: int
    pdf_page_end: int
    topics: tuple[TopicSpec, ...]


REB_S4_TARGET_CHAPTERS: tuple[ChapterSpec, ...] = (
    ChapterSpec(
        number=1,
        reb_unit_number=1,
        title="Fundamentals of Trigonometry",
        slug="fundamentals-of-trigonometry",
        book_page_start=1,
        book_page_end=27,
        pdf_page_start=9,
        pdf_page_end=35,
        topics=(
            TopicSpec("1.0", "Introductory Activity", 1, 1, 1),
            TopicSpec("1.1", "Angles and Their Measurements", 2, 1, 6),
            TopicSpec("1.2", "Trigonometric Ratios", 3, 6, 13),
            TopicSpec("1.3", "Trigonometric Identities", 4, 14, 17),
            TopicSpec("1.4", "Reduction Formulae", 5, 17, 23),
            TopicSpec("1.5", "Triangles and Applications", 6, 23, 27),
        ),
    ),
    ChapterSpec(
        number=2,
        reb_unit_number=2,
        title="Propositional and Predicate Logic",
        slug="propositional-and-predicate-logic",
        book_page_start=28,
        book_page_end=46,
        pdf_page_start=36,
        pdf_page_end=54,
        topics=(
            TopicSpec("2.0", "Introductory Activity", 1, 28, 28),
            TopicSpec("2.1", "Propositions and Truth Tables", 2, 28, 32),
            TopicSpec("2.2", "Logical Connectives", 3, 32, 38),
            TopicSpec("2.3", "Tautologies, Contradictions and Quantifiers", 4, 38, 43),
            TopicSpec("2.4", "Applications of Logic", 5, 43, 46),
        ),
    ),
    ChapterSpec(
        number=3,
        reb_unit_number=4,
        title="Set of Real Numbers",
        slug="set-of-real-numbers",
        book_page_start=58,
        book_page_end=76,
        pdf_page_start=66,
        pdf_page_end=84,
        topics=(
            TopicSpec("4.0", "Introductory Activity", 1, 58, 58),
            TopicSpec("4.1", "Properties of Real Numbers", 2, 58, 62),
            TopicSpec("4.2", "Intervals and Absolute Value", 3, 62, 66),
            TopicSpec("4.3", "Powers, Radicals and Surds", 4, 66, 70),
            TopicSpec("4.4", "Decimal Approximations and Standard Form", 5, 70, 73),
            TopicSpec("4.5", "Application of Exponents and Radicals", 6, 73, 76),
        ),
    ),
    ChapterSpec(
        number=4,
        reb_unit_number=5,
        title="Linear Equations and Inequalities",
        slug="linear-equations-and-inequalities",
        book_page_start=77,
        book_page_end=93,
        pdf_page_start=85,
        pdf_page_end=101,
        topics=(
            TopicSpec("5.0", "Introductory Activity", 1, 77, 77),
            TopicSpec("5.1", "Linear Equations in One Unknown", 2, 77, 81),
            TopicSpec("5.2", "Parametric Equations", 3, 81, 84),
            TopicSpec("5.3", "Simultaneous Linear Equations", 4, 84, 88),
            TopicSpec("5.4", "Linear Inequalities and Applications", 5, 88, 93),
        ),
    ),
    ChapterSpec(
        number=5,
        reb_unit_number=6,
        title="Quadratic Equations and Inequalities",
        slug="quadratic-equations-and-inequalities",
        book_page_start=94,
        book_page_end=108,
        pdf_page_start=102,
        pdf_page_end=116,
        topics=(
            TopicSpec("6.0", "Introductory Activity", 1, 94, 94),
            TopicSpec("6.1", "Equations Reducible to Quadratic Form", 2, 94, 96),
            TopicSpec("6.2", "Solving Quadratic Equations", 3, 96, 99),
            TopicSpec("6.3", "Sum and Product of Roots", 4, 99, 101),
            TopicSpec("6.4", "Sign of a Quadratic Expression", 5, 101, 103),
            TopicSpec("6.5", "Quadratic Inequalities", 6, 103, 106),
            TopicSpec("6.6", "Applications of Quadratic Equations", 7, 106, 108),
        ),
    ),
    ChapterSpec(
        number=6,
        reb_unit_number=7,
        title="Polynomial, Rational and Irrational Functions",
        slug="polynomial-rational-and-irrational-functions",
        book_page_start=109,
        book_page_end=132,
        pdf_page_start=117,
        pdf_page_end=140,
        topics=(
            TopicSpec("7.0", "Introductory Activity", 1, 109, 109),
            TopicSpec("7.1", "Polynomials and Factorisation", 2, 109, 117),
            TopicSpec("7.2", "Domain, Parity and Rational Functions", 3, 117, 125),
            TopicSpec("7.3", "Irrational Functions and Graphical Interpretation", 4, 125, 132),
        ),
    ),
    ChapterSpec(
        number=7,
        reb_unit_number=8,
        title="Limits of Polynomial, Rational and Irrational Functions",
        slug="limits-of-polynomial-rational-and-irrational-functions",
        book_page_start=133,
        book_page_end=162,
        pdf_page_start=141,
        pdf_page_end=170,
        topics=(
            TopicSpec("8.0", "Introductory Activity", 1, 133, 133),
            TopicSpec("8.1", "Concept of Limit of a Function", 2, 133, 140),
            TopicSpec("8.2", "Operations on Limits and Indeterminate Forms", 3, 140, 149),
            TopicSpec("8.3", "Limits at Infinity and Asymptotes", 4, 149, 156),
            TopicSpec("8.4", "Continuity of Functions", 5, 156, 162),
        ),
    ),
    ChapterSpec(
        number=8,
        reb_unit_number=12,
        title="Matrices and Determinants",
        slug="matrices-and-determinants",
        book_page_start=237,
        book_page_end=251,
        pdf_page_start=245,
        pdf_page_end=259,
        topics=(
            TopicSpec("12.0", "Introductory Activity", 1, 237, 237),
            TopicSpec("12.1", "Definition and Types of Matrices of Order 2", 2, 237, 240),
            TopicSpec("12.2", "Operations on Matrices of Order 2", 3, 240, 243),
            TopicSpec("12.3", "Determinant of a 2x2 Matrix", 4, 243, 245),
            TopicSpec("12.4", "Inverse of a 2x2 Matrix", 5, 245, 248),
            TopicSpec("12.5", "Solving Linear Systems Using Matrices", 6, 248, 251),
        ),
    ),
    ChapterSpec(
        number=9,
        reb_unit_number=14,
        title="Measures of Dispersion",
        slug="measures-of-dispersion",
        book_page_start=269,
        book_page_end=284,
        pdf_page_start=277,
        pdf_page_end=292,
        topics=(
            TopicSpec("14.0", "Introductory Activity", 1, 269, 269),
            TopicSpec("14.1", "Range and Interquartile Range", 2, 269, 273),
            TopicSpec("14.2", "Variance", 3, 273, 277),
            TopicSpec("14.3", "Standard Deviation", 4, 277, 281),
            TopicSpec("14.4", "Coefficient of Variation and Applications", 5, 281, 284),
        ),
    ),
    ChapterSpec(
        number=10,
        reb_unit_number=16,
        title="Elementary Probability",
        slug="elementary-probability",
        book_page_start=304,
        book_page_end=315,
        pdf_page_start=312,
        pdf_page_end=323,
        topics=(
            TopicSpec("16.0", "Introductory Activity", 1, 304, 304),
            TopicSpec("16.1", "Random Experiments, Sample Space and Events", 2, 304, 308),
            TopicSpec("16.2", "Definition and Axioms of Probability", 3, 308, 311),
            TopicSpec("16.3", "Properties of Probability and Applications", 4, 311, 315),
        ),
    ),
)

