/**
 * The outside links on the Resources page (Resources.tsx, "Links & books"):
 * where the contests are run, where past papers and their solutions live, the
 * forums where mock contests are posted, places to practise, and the books.
 *
 * Every address was opened or found by search before it went in (AoPS answers
 * scripts with a bot check, so its pages were checked by search). Keep each
 * description to what the link is and when it helps; `note` is for the one
 * thing worth knowing before clicking (free, paid, locked during the contest).
 *
 * `to` is a page inside AMC Guide rather than another site.
 */
export interface ResourceLink {
  name: string;
  /** Who runs it or wrote it. */
  by: string;
  description: string;
  url?: string;
  to?: string;
  note?: string;
}

export interface ResourceGroup {
  id: string;
  name: string;
  blurb: string;
  links: ResourceLink[];
}

export const RESOURCE_GROUPS: ResourceGroup[] = [
  {
    id: 'official',
    name: 'Official contests',
    blurb: 'The MAA runs the AMC 10, AMC 12, AIME and USA(J)MO. Dates, registration and the rules are all here.',
    links: [
      {
        name: 'American Mathematics Competitions',
        by: 'MAA',
        url: 'https://maa.org/student-programs/amc/',
        description: 'The official home of the AMC 8, 10 and 12: what each contest is, who may take it, and how it leads on to the AIME.',
      },
      {
        name: 'AMC registration',
        by: 'MAA',
        url: 'https://maa.org/amcreg/',
        description: 'This year’s dates and deadlines, and how a school or site signs up. Students sit the AMC at a registered site; ask your school’s competition manager first.',
      },
      {
        name: 'AMC policies',
        by: 'MAA',
        url: 'https://maa.org/student-programs/amc/maa-american-mathematics-competitions-policies/',
        description: 'Eligibility, what you may bring into the room, how scores and awards are reported, and the rules on discussing problems after the contest.',
      },
      {
        name: 'MAA Invitational Competitions',
        by: 'MAA',
        url: 'https://maa.org/maa-invitational-competitions/',
        description: 'The AIME, USAJMO and USAMO that follow the AMC 10 and 12: how students qualify and when each is held.',
      },
    ],
  },
  {
    id: 'papers',
    name: 'Past papers and solutions',
    blurb: 'The official papers are in AMC Guide already. These are where they come from, with several solutions per problem, and the cutoffs.',
    links: [
      {
        name: 'Past contests in AMC Guide',
        by: 'AMC Guide',
        to: '/contests',
        description: 'The official AMC 10, AMC 12 and AIME papers, sat timed and graded here, with a write-up for many of the problems.',
      },
      {
        name: 'AMC Problems and Solutions',
        by: 'AoPS Wiki',
        url: 'https://artofproblemsolving.com/wiki/index.php/AMC_Problems_and_Solutions',
        description: 'Every AMC 8, 10 and 12 paper by year, each problem with several community solutions and the answer key.',
      },
      {
        name: 'AIME Problems and Solutions',
        by: 'AoPS Wiki',
        url: 'https://artofproblemsolving.com/wiki/index.php/AIME_Problems_and_Solutions',
        description: 'Every AIME I and II by year, with solutions for each problem. Read more than one: the second solution is often the faster one.',
      },
      {
        name: 'AMC historical results',
        by: 'AoPS Wiki',
        url: 'https://artofproblemsolving.com/wiki/index.php/AMC_historical_results',
        description: 'AIME qualifying cutoffs, USAJMO and USAMO cutoffs and average scores, year by year. Use it to set a target score.',
        note: 'The AIME cutoff rules changed for 2026-27; check the current year’s rules on the MAA site.',
      },
      {
        name: 'Contest Collections',
        by: 'AoPS',
        url: 'https://artofproblemsolving.com/community/c13',
        description: 'Problems from hundreds of contests worldwide, by school year, each with a discussion thread of solutions.',
      },
      {
        name: 'HMMT past tournaments',
        by: 'Harvard-MIT Math Tournament',
        url: 'https://www.hmmt.org/www/archive/problems',
        description: 'Problems and solutions from every HMMT since 1998, by subject. The individual rounds are good AIME practice.',
      },
      {
        name: 'MATHCOUNTS past competitions',
        by: 'MATHCOUNTS',
        url: 'https://www.mathcounts.org/resources/past-competitions',
        description: 'Past middle school papers. A gentler way into the AMC 10 for newer students.',
      },
    ],
  },
  {
    id: 'mocks',
    name: 'Mock contests and forums',
    blurb: 'Fresh problems once you have seen the real papers, and the places people talk them through.',
    links: [
      {
        name: 'Mock contests in AMC Guide',
        by: 'AMC Guide',
        to: '/mock-contests',
        description: 'Full-length AMC 10, AMC 12 and AIME mocks written for this site, timed and graded like the real thing.',
      },
      {
        name: 'AoPS Mock Contests forum',
        by: 'AoPS',
        url: 'https://artofproblemsolving.com/community/c594864_aops_mock_contests',
        description: 'Where students write, post and take mock AMCs, AIMEs and olympiads. Each mock has its own thread with answers and solutions.',
        note: 'Free AoPS account needed to post.',
      },
      {
        name: 'Mock AMC list',
        by: 'AoPS Wiki',
        url: 'https://artofproblemsolving.com/wiki/index.php/Mock_AMC',
        description: 'An index of past mock AMCs by year, with links to each one’s thread.',
      },
      {
        name: 'Mock AIME list',
        by: 'AoPS Wiki',
        url: 'https://artofproblemsolving.com/wiki/index.php/Mock_AIME',
        description: 'The same for mock AIMEs: a long list of past mocks to sit once the real AIMEs are used up.',
      },
      {
        name: 'Contests & Programs forum',
        by: 'AoPS',
        url: 'https://artofproblemsolving.com/community/c5',
        description: 'Discussion of each AMC and AIME after it is given, cutoff talk, and a thread for nearly every past problem.',
        note: 'Locked while a contest is being given, so nobody sees problems early.',
      },
    ],
  },
  {
    id: 'practice',
    name: 'Practice and learning',
    blurb: 'For working on a subject rather than sitting whole papers.',
    links: [
      {
        name: 'Alcumus',
        by: 'AoPS',
        url: 'https://artofproblemsolving.com/alcumus',
        description: 'Free adaptive practice that follows the AoPS Introduction and Intermediate books topic by topic.',
        note: 'Free; needs an AoPS account.',
      },
      {
        name: 'AoPS videos',
        by: 'AoPS',
        url: 'https://artofproblemsolving.com/videos',
        description: 'Video lessons from AoPS that go with its books and courses.',
      },
      {
        name: 'Evan Chen’s olympiad handouts',
        by: 'Evan Chen',
        url: 'https://web.evanchen.cc/olympiad.html',
        description: 'Free handouts and books, among them Euclidean Geometry in Mathematical Olympiads. For the late AIME and past it.',
      },
    ],
  },
  {
    id: 'books',
    name: 'Books',
    blurb: 'Roughly in order: the AoPS Introduction books for the AMC 10, the Intermediate ones for the AMC 12 and AIME, then the problem books.',
    links: [
      {
        name: 'AoPS Introduction series',
        by: 'AoPS',
        url: 'https://artofproblemsolving.com/store/list.php',
        description: 'Introduction to Algebra, Counting & Probability, Geometry and Number Theory: the core of AMC 10 preparation. Each teaches by problems first, with full solutions.',
        note: 'Paid; the store also lists online editions.',
      },
      {
        name: 'Introduction to Counting & Probability',
        by: 'David Patrick, AoPS',
        url: 'https://artofproblemsolving.com/store/book/intro-counting',
        description: 'Permutations, combinations, Pascal’s triangle, expected value, geometric probability and the binomial theorem.',
      },
      {
        name: 'Intermediate Counting & Probability',
        by: 'David Patrick, AoPS',
        url: 'https://artofproblemsolving.com/store/book/intermediate-counting',
        description: 'Picks up where the Introduction book stops: the harder counting and probability of the late AMC 12 and the AIME.',
      },
      {
        name: 'Intermediate Algebra',
        by: 'Richard Rusczyk and Mathew Crawford, AoPS',
        url: 'https://artofproblemsolving.com/store/book/intermediate-algebra',
        description: 'Polynomials, Vieta, inequalities, functional equations, sequences and series. The algebra of the AMC 12 and the AIME.',
      },
      {
        name: 'Precalculus',
        by: 'Richard Rusczyk, AoPS',
        url: 'https://artofproblemsolving.com/store/book/precalculus',
        description: 'Trigonometry, complex numbers, vectors and matrices, with nearly 1,000 problems. Covers the trig on the AMC 12.',
      },
      {
        name: 'The Art of Problem Solving, Volumes 1 and 2',
        by: 'Sandor Lehoczky and Richard Rusczyk',
        url: 'https://artofproblemsolving.com/store/list.php',
        description: 'The classic contest books: Volume 1 for the AMC 10 and 12, Volume 2 (“and Beyond”) for the AIME and up. Dense; best after the Introduction series.',
      },
      {
        name: 'Problem-Solving Strategies',
        by: 'Arthur Engel, Springer',
        url: 'https://www.springer.com/978-0-387-98219-9',
        description: 'Chapters on invariants, extremal principles, pigeonhole and more, each with hundreds of olympiad problems and solutions. For students past the AIME.',
      },
      {
        name: 'The Art and Craft of Problem Solving',
        by: 'Paul Zeitz, Wiley',
        description: 'How to attack a problem you have no method for, then the tools of algebra, combinatorics, number theory and geometry. Has no solutions section.',
        note: 'Third edition (2016); at libraries and bookshops.',
      },
    ],
  },
];
