// Insights (blog). Practical, evergreen guides for business owners in Rwanda.
// Only general advice here: no prices, statistics or client claims unless they are verified.
// Each post: { slug, title, seoTitle (short <title>, max 58 chars), desc (50-175 chars), date (YYYY-MM-DD), readMins, intro, sections: [{ h, p: [..] , list?: [..] }], related: [service slugs] }
export const POSTS = [
  {
    slug: 'website-data-protection-rwanda',
    title: 'Your website and Rwanda’s data protection law: a practical guide for 2026',
    seoTitle: 'Rwanda data protection law: a website guide for 2026', // <title> tag: keep under 58 characters (70 with ' | ZEBRACODE')
    desc: 'If your website has a contact form, newsletter or online shop, it collects personal data. What Rwanda’s data protection law means for your website in 2026.',
    date: '2026-12-11', readMins: 6,
    intro: 'Almost every business website collects personal data: names and phone numbers from a contact form, emails for a newsletter, addresses for deliveries. In Rwanda that data is protected by law, and in 2026 the regulator has made clear that registering is only the first step. Here is what that means for your website, in plain language.',
    sections: [
      { h: 'The law in brief', p: [
        'Rwanda’s Law Nº 058/2021 of 13 October 2021 relating to the protection of personal data and privacy was published in the Official Gazette on 15 October 2021. The National Cyber Security Authority (NCSA) supervises it through its Data Protection and Privacy Office.',
        'Since the law came in, many organisations have registered with that office as data controllers or processors. For 2026, the NCSA’s message has been “Compliance is Beyond Registration”: the regulator now expects organisations to be accountable for how they actually handle personal data, not only to hold a certificate.',
      ] },
      { h: 'What counts as personal data on a website', p: ['If your website lets people reach you or buy from you, it probably collects some of the following.'], list: [
        'Names, phone or WhatsApp numbers and email addresses from contact and quote forms',
        'Email addresses for newsletters or account sign-ups',
        'Delivery addresses and order history in an online shop',
        'CVs and documents uploaded through job or application forms',
        'Technical data such as IP addresses collected by analytics, security tools or embedded videos',
      ] },
      { h: 'Where your website stores data matters', p: [
        'Many websites are hosted on servers outside Rwanda, and many form, email and analytics tools store data abroad. Under Articles 48 to 50 of the law, sharing, transferring or storing personal data outside Rwanda is restricted, and data controllers and processors need authorisation from the NCSA to do it. The law also expects a written contract with whoever receives the data abroad.',
        'So a good first question for your web developer is simple: where exactly is the data from my website stored, and which outside services receive it?',
      ] },
      { h: 'A practical checklist for website owners', p: ['None of this needs to be complicated. Start with these steps.'], list: [
        'List every place your website collects personal data, and what each form actually needs. Remove fields you do not use.',
        'Publish a clear privacy policy: what you collect, why, where it is stored, how long you keep it and how people can contact you about it.',
        'Find out where your hosting, database, email and form tools store data, and whether any of it leaves Rwanda.',
        'Use HTTPS on every page, strong passwords and two-step sign-in for anyone with admin access to the website.',
        'Limit who can see form submissions and customer data, and delete old enquiries you no longer need.',
        'Decide who in your business handles questions and requests about personal data, and how quickly you will respond.',
        'Check your registration with the NCSA Data Protection and Privacy Office, and get professional advice on cross-border storage if your data leaves Rwanda.',
      ] },
      { h: 'Why it is worth doing', p: [
        'Handling data carefully is not only about avoiding problems. Customers are more willing to fill in a form when they can see that their details are respected, and larger clients and partners increasingly ask suppliers how they protect data. A clean, well-documented website makes those conversations easy.',
        'This article is general information, not legal advice. For your specific situation, speak to a qualified lawyer or data protection adviser. If you want help reviewing what your website collects and where it goes, the ZEBRACODE team in Kigali can walk through it with you.',
      ] },
    ],
    sources: [
      ['MINICT: Rwanda passes new law protecting personal data', 'https://minict.gov.rw/news-detail/rwanda-passes-new-law-protecting-personal-data'],
      ['AllAfrica: Why 2026 is the year of accountability for data controllers and processors (26 January 2026)', 'https://allafrica.com/stories/202601260513.html'],
      ['PwC Rwanda: Why data protection in Rwanda goes beyond registration (June 2026)', 'https://www.pwc.com/rw/en/assets/pdf/data-protection-in-rwand.pdf'],
      ['DLA Piper: Data protection laws in Rwanda', 'https://www.dlapiperdataprotection.com/?c=RW&t=law'],
    ],
    related: ['website-development', 'web-application-development', 'business-digitalization'],
  },
  {
    slug: 'rwanda-young-coders-prizes-2026',
    title: 'Rwanda’s young coders in 2026: the competitions and prizes to know',
    seoTitle: 'Rwanda’s young coders in 2026: competitions and prizes', // <title> tag: keep under 58 characters (70 with ' | ZEBRACODE')
    desc: 'A roundup of the 2026 hackathons and tech competitions in Rwanda, from Rwanda Coding Academy’s wins to Rwf90 million in seed funding for young innovators.',
    date: '2026-12-11', readMins: 5,
    intro: '2026 has been a busy year for young Rwandan builders. Students and graduates have taken home prizes for AI tools, satellite early-warning systems and data projects, and some have carried Rwanda’s name to continental stages. Here is a roundup of the competitions that made the news.',
    sections: [
      { h: 'Rwanda Coding Academy keeps winning', p: [
        'In October, Mosqai Shield, a student company from Rwanda Coding Academy built around an AI-powered mosquito tracker, won the 2026 Junior Achievement (JA) Rwanda Company of the Year competition in Kigali. The team received $500 and a trophy. SPKG Company from Saint Ignace TSS placed second and Avoca Glow Rwanda from GS Gacuriro TSS placed third.',
        'Mosqai Shield went on to represent Rwanda at the JA Africa Company of the Year competition in Cape Town from 2 to 4 December, where student companies from 11 African countries pitched. The continental title went to AgroLens Technologies of Nigeria, a student-led AI farming platform.',
        'Earlier in the year, Rwanda Coding Academy was also named among the top 50 schools in the world shortlisted for the $1 million Global Schools Prize 2026.',
      ] },
      { h: 'Space technology for early warning', p: [
        'At the Space Innovation Challenge 2026 Demo Day on 9 June, organised by the Rwanda Space Agency with the Ministry of ICT and Innovation and TRL Space Rwanda, Rwanda Coding Academy again finished first. Its team presented the Satellite Early Sentinel for Africa (SESSA), a satellite-powered early-warning system inspired by frequent landslides. Hope Haven Christian School came second and Ecole des Sciences Byimana third.',
      ] },
      { h: 'Rwf90 million in seed funding for young innovators', p: [
        'In June, the Digital Skills for Employability (DSE) Programme Hackathon closed with an awards ceremony in Kigali. Twenty winners from 230 participants shared Rwf90 million in seed funding for projects in healthcare, education, agriculture, business and financial inclusion. Among them was e-Mboni, whose founder received Rwf7.5 million.',
      ] },
      { h: 'Data and water: hackathons with a public mission', p: [
        'In March, the Rwanda Water Resources Board and the ARCOS Network awarded the winners of the 3rd Water Resources Modeling Hackathon, which focused on water modelling and erosion control.',
        'The National Institute of Statistics of Rwanda (NISR) ran its 2026 Big Data Hackathon for university students, who built data-science solutions using NISR and other open datasets. After a coaching and mentorship phase, the awarding ceremony is scheduled for 11 December 2026, with laptops for the top three teams.',
      ] },
      { h: 'What this means for businesses in Rwanda', p: [
        'These competitions show a growing pool of young developers who can build practical software: AI tools, data dashboards, mobile apps and systems that solve local problems. For businesses, that means more local talent to build with, and more reason to bring your own operations online.',
        'At ZEBRACODE we build websites, apps and software in Kigali, and through ZEBRACODE Academy we train the next generation of builders. Congratulations to every team that competed this year.',
      ] },
    ],
    sources: [
      ['The New Times: AI-powered mosquito tracker wins JA Rwanda’s Company of the Year Competition (22 October 2026)', 'https://www.newtimes.co.rw/article/39895/news/featured/ai-powered-mosquito-tracker-wins-ja-rwandas-company-of-the-year-competition/amp'],
      ['TechEconomy: Nigerian student startup wins JA Africa’s 2026 Company of the Year (7 December 2026)', 'https://techeconomy.ng/nigerian-students-win-ja-africa-company-of-the-year-2026'],
      ['The New Times: Rwanda Coding Academy shortlisted for $1m Global Schools Prize (1 May 2026)', 'https://www.newtimes.co.rw/article/35309/news/education/rwanda-coding-academy-shortlisted-for-1m-global-schools-prize'],
      ['AllAfrica: Students compete in Space Innovation Challenge (June 2026)', 'https://allafrica.com/stories/202606100575.html'],
      ['AllAfrica: DSE Talent Connect showcases youth innovation, awards Rwf90m in seed funding (17 June 2026)', 'https://allafrica.com/stories/202606170222.html'],
      ['Rwanda Water Resources Board: RWB awards young innovators at the 3rd Water Resources Modeling Hackathon (26 March 2026)', 'https://www.rwb.rw/actualites/info-details/rwb-awards-young-innovators-at-the-3rd-water-resources-modeling-hackathon'],
      ['NISR: 2026 Big Data Hackathon Competition', 'https://statistics.gov.rw/about/hackathon/2026-hackathon-competition'],
    ],
    related: ['technology-training', 'software-development', 'ai-training-monitoring'],
  },
  {
    slug: 'choosing-a-website-developer-in-rwanda',
    title: 'How to choose a website developer in Rwanda: 8 questions to ask',
    seoTitle: 'Choosing a website developer in Rwanda: 8 questions', // <title> tag: keep under 58 characters (70 with ' | ZEBRACODE')
    desc: 'Eight questions to ask any web developer or agency in Rwanda before you pay a deposit, so you get a website that works for your business.',
    date: '2026-12-11', readMins: 6,
    intro: 'A website is a long-term tool for your business, so the team that builds it matters as much as the design. Before you agree on a price or pay a deposit, ask these eight questions. Good developers will be happy to answer them clearly.',
    sections: [
      { h: '1. Can I see websites you have built?', p: ['Ask for live links, not only screenshots, and open them on your phone. Check that pages load quickly, text is easy to read and buttons are easy to tap. If a team is new, ask what they have built for themselves and how they would approach your project.'] },
      { h: '2. Who owns the website and the domain when the project is finished?', p: ['Your domain name (for example yourbusiness.rw or yourbusiness.com) should be registered in your name, and you should receive the logins. Agree in writing who owns the design and the code once you have paid.'] },
      { h: '3. Will it work well on phones?', p: ['Most of your visitors will arrive on a phone, often on mobile data. Ask how the developer tests on small screens and slower connections, and ask to see a draft on your own phone before launch.'] },
      { h: '4. How will customers contact me from the website?', p: ['A website should make it easy to reach you. Ask about a WhatsApp button with a ready-written message, a phone link that dials with one tap, a simple contact form and where those messages will arrive.'] },
      { h: '5. Will people be able to find it on Google?', p: ['Ask what the developer does so search engines can read the site: a clear title and description for every page, a sitemap, fast loading and connecting the site to Google Search Console. Also ask whether they can help set up your Google Business Profile, which is how you appear on Google Maps.'] },
      { h: '6. Can I update the content myself?', p: ['Find out how you will change prices, photos, opening hours or news after launch. Some businesses prefer to edit pages themselves; others prefer to send changes to the developer. Either is fine, as long as you agree on it before work starts.'] },
      { h: '7. What happens after launch?', p: ['Ask about hosting, renewals for the domain, security updates, backups and who to call if something stops working. Get the yearly costs in writing so there are no surprises.'] },
      { h: '8. What is the timeline, and what do you need from me?', p: ['Delays often come from waiting for content. Ask for a simple plan with dates for the draft, your feedback and launch, and a list of what you need to provide: logo, photos, text about your services and contact details.'] },
      { h: 'Before you sign', p: ['Put the scope, price, payment stages, timeline and ownership in a short written agreement. A clear agreement protects you and the developer, and it makes the whole project calmer.'] },
    ],
    related: ['website-development', 'ui-ux-design', 'digital-marketing'],
  },
  {
    slug: 'what-a-small-business-website-needs',
    title: 'What every small business website needs to bring in customers',
    seoTitle: 'What a small business website needs to win customers', // <title> tag: keep under 58 characters (70 with ' | ZEBRACODE')
    desc: 'The pages and features a small business website needs to turn visitors into customers: clear services, easy contact, trust signals and Google visibility.',
    date: '2026-12-11', readMins: 5,
    intro: 'A small business website does not need to be large. It needs to answer a visitor’s questions quickly and make it easy for them to contact you. Here is what to include.',
    sections: [
      { h: 'A home page that says what you do in one sentence', p: ['Visitors decide in seconds whether they are in the right place. Say what you offer, who it is for and where you are, at the top of the page, followed by one clear button such as “Get a quote” or “Chat on WhatsApp”.'] },
      { h: 'A page for each main service', p: ['Give each service its own page: what it includes, who it suits, how it works and how to order it. Separate pages help customers find exactly what they need, and they help search engines show the right page for the right search.'] },
      { h: 'Contact options that work on a phone', p: ['Most customers will contact you from their phone, so make every option one tap away.'], list: ['A WhatsApp button with a ready-written first message', 'A phone number that dials when tapped', 'A short contact form that asks only what you need', 'Your address with a link to Google Maps', 'Your opening hours and how quickly you reply'] },
      { h: 'Proof that you are real and reliable', p: ['People buy from businesses they trust. Show photos of your real work, team or premises, explain who you are on an About page, and add reviews from real customers once you have them, with their permission. Honest, specific proof works better than big promises.'] },
      { h: 'Clear answers to common questions', p: ['A short FAQ saves you time and builds confidence: how ordering works, delivery or timelines, payment methods and what happens after the sale.'] },
      { h: 'Speed and a good experience on mobile', p: ['Compress images, avoid heavy effects and test the site on an ordinary phone using mobile data. A fast site keeps visitors on the page and is easier for search engines to rank.'] },
      { h: 'Connection to Google', p: ['Add the site to Google Search Console, submit its sitemap and create a Google Business Profile with the same name, address and phone number that appear on the website. Keeping those details identical everywhere helps Google trust your listing.'] },
    ],
    related: ['website-development', 'digital-marketing', 'business-digitalization'],
  },
  {
    slug: 'website-or-social-media-page',
    title: 'Website or social media page: does your business need both?',
    seoTitle: 'Website or social media page: do you need both?', // <title> tag: keep under 58 characters (70 with ' | ZEBRACODE')
    desc: 'Social media and a website do different jobs for a business. How they work together, and when it is time to add a website to your Instagram or TikTok.',
    date: '2026-12-11', readMins: 4,
    intro: 'Many businesses start on Instagram, TikTok, Facebook or WhatsApp, and that is a good start. But social media and a website do different jobs. Here is how they fit together.',
    sections: [
      { h: 'What social media does well', p: ['Social media is where people discover you. Short videos, photos and stories show your products, your team and your personality, and they make it easy for customers to share you with friends.'] },
      { h: 'What a website does that social media cannot', p: ['A website is the place you own. Its content does not depend on an algorithm, it is found when people search on Google, and it can hold everything a customer needs to decide: full service details, prices or quotes, answers to questions, booking or ordering, and your contact details in one place.'] },
      { h: 'How they work together', p: ['Use social media to attract attention and your website to convert it. Put your website link in every profile, link posts to the matching service page, and add your social profiles to the website so customers can follow you. When someone searches your business name, both appear and back each other up.'] },
      { h: 'Signs it is time for a website', p: ['If any of these sound familiar, a website will save you time and bring in more serious enquiries.'], list: ['You answer the same questions in your messages every day', 'Customers ask whether you are a real, registered business', 'You want to appear when people search on Google', 'You want to take bookings, orders or quote requests without back-and-forth', 'You are pitching to companies or organisations that expect a professional website'] },
      { h: 'Start simple', p: ['You do not need a large site on day one. A clear home page, one page per main service, an About page and easy contact options are enough to start, and you can grow from there.'] },
    ],
    related: ['website-development', 'digital-marketing', 'ui-ux-design'],
  },
];

export const postBySlug = (slug) => POSTS.find((p) => p.slug === slug);
