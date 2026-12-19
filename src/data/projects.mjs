// Portfolio. `kind` states honestly what each item is:
//   product = real ZEBRACODE product, concept = design/demonstration (NOT client work), client = delivered client project.
// Add a `client` entry only for real, approved work. Technologies appear only where verified.
// `hidden: true` keeps an entry off the site everywhere (cards, work pages, service examples, llms.txt).
import { LAUNCHED } from '../site.mjs';

export const KINDS = {
  product: { label: 'Internal product', note: 'Built and maintained by ZEBRACODE.' },
  concept: { label: 'Concept design', note: 'A ZEBRACODE demonstration, not a delivered client project.' },
  client: { label: 'Client project', note: 'Delivered for a client.' },
};

export const CATEGORIES = [
  { id: 'all', label: 'All projects' },
  { id: 'websites', label: 'Websites' },
  { id: 'apps', label: 'Mobile applications' },
  { id: 'webapps', label: 'Web applications' },
  { id: 'uiux', label: 'UI/UX design' },
  { id: 'products', label: 'Digital products' },
];

const ALL_PROJECTS = [
  {
    slug: 'swiftmarket', name: 'SwiftMarket', kind: 'product', cats: ['products', 'webapps'], category: 'Digital product · E-commerce',
    visual: 'swiftmarket-dashboard', alt: 'Illustrative preview of the SwiftMarket merchant dashboard with revenue chart and recent orders',
    short: 'A hosted platform for launching and running an online store without starting from zero.',
    overview: 'SwiftMarket is ZEBRACODE\'s own e-commerce platform. It lets a business set up an online store, manage products and orders, take payments and see how the store is performing, all from one place.',
    problem: 'Small and growing businesses want to sell online but often cannot afford, or do not want to manage, a custom-built store with separate hosting.',
    solution: 'SwiftMarket is a hosted product: sign up, set up your store, and start managing products and orders without separate hosting. A merchant dashboard serves the store owner, and a customer storefront serves their shoppers.',
    features: ['Store management', 'Product catalogue', 'Order management', 'Payments', 'Analytics', 'Customer storefront and merchant dashboard'],
    tech: ['Next.js', 'Tailwind CSS', 'Cloudinary (image uploads)'],
    techNote: 'Verified from the SwiftMarket deployment history.',
    outcomes: null,
    link: { href: '/swiftmarket/', label: 'Explore SwiftMarket' },
    serviceSlugs: ['ready-made-products', 'web-application-development'],
    hidden: !LAUNCHED.swiftmarket,
  },
  {
    slug: 'hotel-booking-concept', name: 'Hotel booking website', kind: 'concept', cats: ['websites', 'uiux'], category: 'Concept · Website · Hospitality',
    visual: 'hotel-booking', alt: 'Concept design for a hotel booking website with search bar and room cards',
    short: 'A design demonstration of a booking-focused hotel website with a simple search and clear room options.',
    overview: 'This is a ZEBRACODE concept showing how a hotel or lodge could present rooms and let guests search dates in a few taps. It is a demonstration of our approach, not a delivered client project.',
    problem: 'Hotel sites often bury availability and prices behind many clicks, which sends guests to booking platforms instead.',
    solution: 'The concept puts search first, shows room types with clear prices, and keeps the layout calm and mobile-friendly. Multilingual content could be added where a venue needs it.',
    features: ['Date and guest search', 'Room cards with prices', 'Mobile-first layout', 'Clear booking call to action'],
    tech: null, techNote: '', outcomes: null,
    link: null,
    serviceSlugs: ['website-development', 'ui-ux-design'],
  },
  {
    slug: 'delivery-tracking-concept', name: 'Delivery tracking app', kind: 'concept', cats: ['apps', 'uiux'], category: 'Concept · Mobile app · Logistics',
    visual: 'delivery-app', alt: 'Concept design for a delivery tracking mobile app showing a route map and arrival time',
    short: 'A design demonstration of live delivery tracking: route map, courier details and a clear arrival time.',
    overview: 'This concept explores what a customer wants to see when waiting for a delivery: where the courier is, how far away they are and when they will arrive. It is a demonstration, not a delivered client project.',
    problem: 'Customers waiting for deliveries keep calling to ask where their order is.',
    solution: 'A single screen shows the live route, the courier and the estimated arrival, with a progress bar that makes status obvious at a glance.',
    features: ['Live route map', 'Courier information', 'Estimated arrival time', 'Progress status'],
    tech: null, techNote: '', outcomes: null,
    link: null,
    serviceSlugs: ['mobile-app-development', 'ui-ux-design'],
  },
  {
    slug: 'payments-dashboard-concept', name: 'Payments dashboard', kind: 'concept', cats: ['uiux', 'webapps'], category: 'Concept · UI/UX · Fintech',
    visual: 'payments-dashboard', alt: 'Concept design for a merchant payments dashboard with balance, weekly chart and transactions',
    short: 'A design demonstration of a merchant payments dashboard built for clarity at a glance.',
    overview: 'This concept shows how a merchant could see their balance, weekly performance and latest transactions on one calm screen. It is a ZEBRACODE demonstration, not a delivered client project.',
    problem: 'Payment dashboards often overload merchants with numbers, making it hard to see what matters.',
    solution: 'The concept leads with the balance, shows the week as a simple chart and lists the latest transactions with clear plus and minus colours.',
    features: ['Balance overview', 'Weekly chart', 'Transaction list', 'Clear positive and negative states'],
    tech: null, techNote: '', outcomes: null,
    link: null,
    serviceSlugs: ['ui-ux-design', 'web-application-development'],
  },
];

export const PROJECTS = ALL_PROJECTS.filter((p) => !p.hidden);
export const projectBySlug = Object.fromEntries(PROJECTS.map((p) => [p.slug, p]));
