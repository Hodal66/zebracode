// Pages for the searches people in Rwanda actually type ("website developer Kigali", ...).
// Each one is a real guide to that need, written for Rwandan businesses, not a copy of a service page.
import { LAUNCHED } from '../site.mjs';

const SM = LAUNCHED.swiftmarket; // SwiftMarket text below only shows once it launches

export const LOCAL = [
  {
    slug: 'website-developer-kigali', icon: 'globe', visual: 'browser', service: 'website-development',
    title: 'Website Developer in Kigali',
    h1: 'Website developer in Kigali for businesses that want to be found',
    desc: 'ZEBRACODE is a website developer in Kigali, Kicukiro. Fast, mobile-first business websites in English, French or Kinyarwanda, with a clear written quote.',
    lead: 'We are a web development team based in Kicukiro, Giporoso. We build fast, mobile-first websites for Rwandan businesses, schools, clinics, hotels and organisations, and we meet you in person or online.',
    gets: [
      'A site that loads quickly on phones and mobile data',
      'Pages for each service, with a clear way to call, WhatsApp or book',
      'Content in English, French, Kinyarwanda or Kiswahili',
      'Setup for Google Search and Google Maps',
      'A simple way to update text and photos yourself',
      'Your domain and accounts registered in your name',
    ],
    local: [
      { t: 'Meet in Kigali', d: 'We are in Kicukiro, Giporoso, KK18. You can meet the team, review designs together and ask questions face to face.' },
      { t: 'Built for phones first', d: 'Most visitors in Rwanda will open your site on a phone, often on mobile data, so we design for small screens and light pages first.' },
      { t: 'Your languages', d: 'Your customers may search in English, French or Kinyarwanda. We can publish your site in the languages your customers use.' },
      { t: 'Data protection in mind', d: 'If your site collects personal data, Rwanda’s data protection law applies. We build forms that collect only what you need and explain where data is stored.' },
    ],
    faqs: [
      { q: 'How much does a website cost in Kigali?', a: 'It depends on the number of pages, languages and features such as booking or online payments. Send us what you need and we will reply within one business day with a clear written quote.' },
      { q: 'How long does it take to build a website?', a: 'A small business website usually takes two to four weeks once we have your content. Larger sites with more features take longer, and we agree the timeline before we start.' },
      { q: 'Do you work with businesses outside Kigali?', a: 'Yes. We work with clients across Rwanda and abroad. Most of the work can be done online, and we meet in Kigali when that helps.' },
      { q: 'Will I own my website and domain?', a: 'Yes. Your domain and accounts should be registered in your name, and we hand over the logins at the end of the project.' },
    ],
  },
  {
    slug: 'ecommerce-website-rwanda', icon: 'cart', visual: 'browser', service: 'website-development', alt: SM ? 'swiftmarket' : null,
    title: 'E-commerce Website in Rwanda',
    h1: SM ? 'E-commerce website in Rwanda: two ways to start selling online' : 'E-commerce website in Rwanda: start selling online',
    desc: SM ? 'Sell online in Rwanda with ZEBRACODE: start with SwiftMarket, our ready online store, or get a custom e-commerce website built for your business in Kigali.'
      : 'Sell online in Rwanda with ZEBRACODE: get an e-commerce website built for your business in Kigali, with a mobile checkout, order management and WhatsApp.',
    lead: SM ? 'Whether you sell clothes, electronics, cosmetics or food, there are two ways to sell online with us: open a ready store on SwiftMarket today, or have a custom e-commerce website built around how your business works.'
      : 'Whether you sell clothes, electronics, cosmetics or food, we build an e-commerce website around how your business works.',
    gets: [
      'Product pages with photos and prices',
      'A cart and checkout that work well on phones',
      'Order and customer management in a dashboard',
      'Payment options agreed with you',
      'Customers can ask questions on WhatsApp before buying',
      'Setup for Google Search so shoppers can find your products',
    ],
    local: [
      ...(SM ? [{ t: 'Start small with SwiftMarket', d: 'SwiftMarket is our ready online store. You can start on the Free plan with up to 10 products and move to Basic or Pro as your shop grows.' }] : []),
      { t: SM ? 'Or go custom' : 'Your design, your features', d: 'If you need your own design, special features or links to your stock system, we build a custom e-commerce website for you.' },
      { t: 'Delivery planned with you', d: 'In a custom store, we set up the delivery zones, fees and pickup options you need for Kigali and other provinces.' },
      { t: 'Payments we discuss with you', d: 'We agree with you which payment options your store will offer, including cash on delivery, and explain what each one needs.' },
    ],
    faqs: [
      ...(SM ? [
        { q: 'Should I choose SwiftMarket or a custom website?', a: 'SwiftMarket is the fastest and cheapest way to start, with plans from Free. A custom website suits businesses that need their own design or special features. We can help you choose.' },
        { q: 'How much does SwiftMarket cost?', a: 'SwiftMarket has a Free plan, Basic at $19 per month and Pro at $49 per month, with a discount for annual billing. See the SwiftMarket page for what each plan includes.' },
      ] : []),
      { q: 'Can customers pay online?', a: 'Payment options depend on your store and the providers available to your business. We agree with you which options to offer, including cash on delivery.' },
      { q: 'Can I add my own products and prices?', a: 'Yes. You add and edit your products, photos and prices yourself from a simple dashboard.' },
    ],
  },
  {
    slug: 'mobile-app-developer-rwanda', icon: 'phone', visual: 'phone', service: 'mobile-app-development',
    title: 'Mobile App Developer in Rwanda',
    h1: 'Mobile app developer in Rwanda, from idea to app store',
    desc: 'ZEBRACODE builds Android and iOS apps in Kigali, Rwanda: planned with real users, designed for everyday phones and published to Google Play and the App Store.',
    lead: 'We turn app ideas into Android and iOS apps that people in Rwanda can install and use every day. We plan with your real users, design for the phones they actually own and help you publish to the app stores.',
    gets: [
      'A clear plan of screens and features before any code',
      'Designs you can click through and test',
      'Apps for Android, iOS or both',
      'An admin dashboard to manage your data',
      'Help publishing to Google Play and the App Store',
      'Support and updates after launch',
    ],
    local: [
      { t: 'Android first, when it fits', d: 'Most phones in Rwanda run Android. If your budget is tight, starting on Android and adding iOS later can make sense, and we will tell you honestly.' },
      { t: 'Works on everyday phones', d: 'We test on affordable phones and slow connections, not only on new devices, and keep apps small to download.' },
      { t: 'Sometimes a web app is better', d: 'If your users do not need to install anything, a web app that runs in the browser can cost less. We help you decide.' },
      { t: 'Talk to us in Kigali', d: 'Our team is in Kicukiro. You can meet us to discuss your idea before you commit to anything.' },
    ],
    faqs: [
      { q: 'How much does it cost to build an app in Rwanda?', a: 'It depends on the number of screens, features, and whether you need Android, iOS or both. Send your idea and we will reply within one business day with questions and a clear quote.' },
      { q: 'How long does it take to build an app?', a: 'A focused first version often takes one to three months. We build in stages so you can review working features early.' },
      { q: 'Do you publish the app to the stores?', a: 'Yes. We guide you through the developer accounts, the store listing and the submission to Google Play and the App Store.' },
      { q: 'Should I build an app or a website first?', a: 'If customers mainly need to find and contact you, start with a website. If they will use your service often, an app can be worth it. We help you choose.' },
    ],
  },
  {
    slug: 'business-software-rwanda', icon: 'flow', visual: 'dashboard', service: 'business-digitalization', alt: 'web-application-development',
    title: 'Business Software in Rwanda',
    h1: 'Business software in Rwanda: replace paper and spreadsheets',
    desc: 'ZEBRACODE builds business software in Kigali, Rwanda: booking, stock, sales and reporting systems that replace paper records and scattered spreadsheets.',
    lead: 'Many Rwandan businesses still run on notebooks, Excel files and WhatsApp groups. We build simple systems for bookings, stock, sales, students or clients, so your team works from one place and you see your numbers clearly.',
    gets: [
      'One system instead of notebooks and scattered files',
      'Accounts for each staff member with the right access',
      'Reports on sales, stock or bookings when you need them',
      'Works on computers, tablets and phones',
      'Training for your team so they actually use it',
      'Support after launch as your business grows',
    ],
    local: [
      { t: 'Start with one process', d: 'We start with the process that wastes the most time, such as bookings or stock, and add more once it works well.' },
      { t: 'Simple for your team', d: 'Your staff should not need technical skills. We design screens around their daily work and train them on site in Kigali or online.' },
      { t: 'Ready-made or custom', d: 'If one of our ready-made products fits, you can launch faster. If not, we build a system around how you work.' },
      { t: 'Your data, protected', d: 'Access is limited by role, and we explain where your data is stored and how it is backed up.' },
    ],
    faqs: [
      { q: 'What kind of systems can you build?', a: 'Booking and appointment systems, stock and sales records, student and school management, client records, internal dashboards and reports, and other tools your business needs.' },
      { q: 'How much does business software cost?', a: 'It depends on the processes, users and reports you need. We start with a short conversation and reply with a clear written quote.' },
      { q: 'Can you take over a system we already have?', a: 'Often, yes. We review what exists, keep what works and improve or replace the rest.' },
      { q: 'Will my team need training?', a: 'We include training so your team is comfortable with the system, and we stay available for questions after launch.' },
    ],
  },
];
