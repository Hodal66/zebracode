// ZEBRACODE Academy courses. Durations, fees and schedules are NOT confirmed, so pages say so and route to registration.
export const COURSES = [
  {
    slug: 'web-development', name: 'Web Development', icon: 'globe', level: 'Beginner friendly',
    short: 'Learn to design, build and publish websites from scratch.',
    intro: 'This course takes you from how the web works to publishing a real website. You learn the building blocks of every site and put them together in projects.',
    learn: ['How websites work: browsers, servers and the web', 'Structuring pages with HTML', 'Styling and responsive layouts with CSS', 'Making pages interactive with JavaScript', 'Working with forms and simple data', 'Publishing your site online'],
    audience: ['Beginners who want to start a career in tech', 'Small-business owners who want to understand their own website', 'Designers who want to code their own work'],
    requirements: ['A laptop or computer', 'Basic computer skills', 'Curiosity and regular practice time'],
  },
  {
    slug: 'mobile-app-development', name: 'Mobile App Development', icon: 'phone', level: 'Some programming helps',
    short: 'Build apps for phones and learn how an app goes from idea to store.',
    intro: 'Learn how mobile apps are planned, designed and built. You work through the pieces every app needs and build an app of your own.',
    learn: ['Planning an app: users, features and screens', 'Building mobile interfaces', 'Navigation, lists and forms', 'Storing and fetching data', 'Testing on real devices', 'Preparing an app for store release'],
    audience: ['Learners with basic programming knowledge', 'Web developers moving into mobile', 'Entrepreneurs who want to understand app development'],
    requirements: ['A laptop', 'Basic programming familiarity is helpful; ask us if unsure', 'A phone for testing is helpful'],
  },
  {
    slug: 'ui-ux-design', name: 'UI/UX Design', icon: 'pen', level: 'Beginner friendly',
    short: 'Design interfaces people understand, using the process professional designers follow.',
    intro: 'This course teaches how to understand users and turn that understanding into clear, attractive interfaces, from rough sketches to clickable prototypes.',
    learn: ['What UX and UI mean and how they differ', 'Understanding users and their problems', 'Wireframes and user flows', 'Typography, colour and layout', 'Building a consistent design system', 'Prototyping and testing designs'],
    audience: ['Aspiring designers', 'Developers who want better design skills', 'Founders who want to shape their product'],
    requirements: ['A laptop', 'No design experience required', 'Willingness to practise and receive feedback'],
  },
  {
    slug: 'programming', name: 'Programming', icon: 'code', level: 'Beginner friendly',
    short: 'The core skills behind all software: logic, data and problem solving.',
    intro: 'Start with the foundations that apply to every language: thinking in steps, working with data and writing code that other people can read.',
    learn: ['Thinking like a programmer', 'Variables, conditions and loops', 'Functions and organising code', 'Working with data structures', 'Reading errors and debugging', 'Building small programs end to end'],
    audience: ['Complete beginners', 'Students preparing for technical studies', 'Professionals who want to automate their work'],
    requirements: ['A laptop or computer', 'No prior programming needed', 'Regular practice'],
  },
  {
    slug: 'digital-marketing', name: 'Digital Marketing', icon: 'megaphone', level: 'Beginner friendly',
    short: 'Learn to reach customers online with content, social media and search.',
    intro: 'This course shows how businesses get found and chosen online. You learn to plan, publish and measure marketing that supports real goals.',
    learn: ['Understanding audiences and positioning', 'Planning content and social media', 'Writing for the web', 'Search engine basics', 'Running and reviewing campaigns', 'Measuring what works'],
    audience: ['Business owners and managers', 'Social media managers and job seekers', 'Anyone promoting a product or service'],
    requirements: ['A phone or laptop with internet', 'No prior marketing experience required', 'A business or idea to practise on is helpful'],
  },
  {
    slug: 'ai-for-business', name: 'Artificial Intelligence for Business', icon: 'cpu', level: 'No technical background needed',
    short: 'Understand AI tools and use them safely and productively at work.',
    intro: 'A practical, hype-free introduction to AI for working professionals. You learn what AI can and cannot do and how to use it responsibly in everyday tasks.',
    learn: ['What AI is and where it helps', 'Writing effective prompts', 'Using AI for writing, research and analysis', 'Accuracy, privacy and safe use', 'Finding opportunities in your own workflow', 'Introducing AI to a team'],
    audience: ['Managers and business owners', 'Office and administrative professionals', 'Teams that want a shared understanding of AI'],
    requirements: ['A laptop or phone with internet', 'No technical background needed', 'Real tasks from your work to practise on'],
  },
];

export const courseBySlug = Object.fromEntries(COURSES.map((c) => [c.slug, c]));
