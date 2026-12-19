// Single source of truth for company facts. Only verified details live here.
export const SITE = {
  name: 'ZEBRACODE',
  url: 'https://zebracode.app',
  email: 'Zebracode25@gmail.com',
  phone: '+250 782 439 775',
  waNumber: '250782439775',
  address: 'Kigali, Kicukiro, Giporoso, KK18, Rwanda',
  addressShort: 'Kigali, Rwanda',
  mapsUrl: 'https://www.google.com/maps/search/?api=1&query=Giporoso%2C+Kicukiro%2C+Kigali%2C+Rwanda',
  reply: 'within one business day',
  videoSrc: 'https://player.cloudinary.com/embed/?cloud_name=drup6zubq&public_id=image-to-video%2Fi2v_71ffa3bcbd084a5d95999e121ebbd0da&player%5Bautoplay%5D=true&player%5Bmuted%5D=true&player%5Bloop%5D=true&player%5Bcontrols%5D=false',
  team: [
    { name: 'Muheto Hodal', role: 'System Manager', initials: 'MH', url: 'https://hodalmuheto.zebracode.app/' },
    // url / sameAs: personal site and profiles, linked from the team card and the founder schema.
    { name: 'Muhire Gilbert', role: 'Software Design Engineer', initials: 'MG', url: 'https://gilbertmuhire.zebracode.app/', sameAs: ['https://github.com/dev-gilbert', 'https://www.linkedin.com/in/gilbert-muhire'] },
    { name: 'Hakizimana Pascal', role: 'UI/UX Designer', initials: 'HP', url: 'https://pascalhakizimana.zebracode.app/' },
  ],
  // Official ZEBRACODE profiles (from the company's Platform Registration Tracker). Used in the footer and as schema.org sameAs.
  social: [
    ['Facebook', 'https://www.facebook.com/profile.php?id=61596414667793'],
    ['Instagram', 'https://www.instagram.com/zebracode250/'],
    ['TikTok', 'https://www.tiktok.com/@zebracode250'],
    ['X', 'https://x.com/Zebracoderw'],
    ['Threads', 'https://www.threads.com/@zebracode250'],
    ['Pinterest', 'https://www.pinterest.com/zebracode25/'],
    ['Behance', 'https://www.behance.net/zebracode6'],
    ['Dribbble', 'https://dribbble.com/zebra-code'],
    ['GitHub', 'https://github.com/Zebra-Code-250'],
  ],
  // Real client feedback ONLY. Leave empty until a client has approved a quote. Each entry: { quote, name, role, company }
  testimonials: [],
};

// Products that are switched off until they launch. While a flag is false the product's pages are not
// built and every link, card, plan, FAQ and mention of it is left out of the site. Set it to true and
// rebuild (node scripts/build.mjs) to put everything back.
export const LAUNCHED = {
  swiftmarket: false,
};

export const wa = (msg) => `https://wa.me/${SITE.waNumber}?text=${encodeURIComponent(msg)}`;
export const waService = (name) => wa(`Hello ZEBRACODE, I am interested in your ${name} service. I would like to know more about your services and pricing.`);
