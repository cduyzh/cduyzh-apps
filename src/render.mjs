const labels = {
  en: {
    apps: 'All apps',
    collection: 'Mac app directory',
    guide: 'Which app do I need?',
    language: '中文',
    navigation: 'Main',
    pending: 'Project page pending',
    product: 'Product page',
    profile: 'Personal website',
    skip: 'Skip to the app directory',
    socialImage: 'cduyzh Mac Apps',
  },
  'zh-CN': {
    apps: '全部应用',
    collection: 'Mac 应用目录',
    guide: '按任务找应用',
    language: 'English',
    navigation: '主导航',
    pending: '项目页暂未公开',
    product: '产品页',
    profile: '个人主页',
    skip: '跳至应用目录',
    socialImage: 'cduyzh Mac 工具集',
  },
};

const characters = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
const escape = (value) => value.replace(/[&<>"']/g, (character) => characters[character]);
const absolute = ({ baseUrl }, path) => new URL(path, baseUrl).href;
const localHref = (path) => path === '/' ? './' : `.${path}`;
const arrow = '<span aria-hidden="true">↗</span>';
const cover = '/assets/social-card.png';

export function appUrl(app, language) {
  return app.locales[language].url ?? app.githubUrl;
}

export function alternateUrls(site) {
  return {
    ...Object.fromEntries(Object.entries(site.locales).map(([key, locale]) => [key, absolute(site, locale.path)])),
    'x-default': absolute(site, site.locales.en.path),
  };
}

function schema({ site, apps }, language) {
  const locale = site.locales[language];
  const canonical = absolute(site, locale.path);
  const authorId = `${site.author.url}#person`;
  const websiteId = `${site.baseUrl}#website`;
  const listId = `${canonical}#app-list`;

  return {
    '@context': 'https://schema.org',
    '@graph': [
      {
        '@type': 'Person', '@id': authorId, name: site.author.name,
        url: site.author.url, sameAs: [site.author.githubUrl],
      },
      {
        '@type': 'WebSite', '@id': websiteId, name: site.locales.en.name,
        url: site.baseUrl, inLanguage: Object.keys(site.locales), publisher: { '@id': authorId },
      },
      {
        '@type': 'CollectionPage', '@id': `${canonical}#webpage`, name: locale.heading,
        url: canonical, description: locale.description, inLanguage: language,
        isPartOf: { '@id': websiteId }, about: { '@id': listId }, mainEntity: { '@id': listId },
      },
      {
        '@type': 'ItemList', '@id': listId, name: labels[language].collection,
        numberOfItems: apps.length,
        itemListElement: apps.map((app, index) => {
          const { title, description } = app.locales[language];
          return {
            '@type': 'ListItem', position: index + 1,
            item: {
              '@type': 'SoftwareApplication', '@id': `${site.baseUrl}#${app.id}`,
              name: app.name, alternateName: title === app.name ? undefined : title,
              description, operatingSystem: 'macOS', applicationCategory: 'UtilitiesApplication',
              image: absolute(site, app.icon), url: appUrl(app, language),
              author: { '@id': authorId },
            },
          };
        }),
      },
    ],
  };
}

function appIcon(app, className, options = '') {
  return `<img class="${className}" src="${escape(app.icon)}" alt="" width="256" height="256" decoding="async"${options}>`;
}

function appCards(apps, language) {
  const copy = labels[language];
  return apps.map((app, index) => {
    const { title, category, description, url, linkLabel } = app.locales[language];
    const href = appUrl(app, language);
    const caption = linkLabel ?? (url ? copy.product : 'GitHub');
    const action = href
      ? `<a class="app-link" href="${escape(href)}" aria-label="${escape(`${title} · ${caption}`)}">${escape(caption)} ${arrow}</a>`
      : `<p class="app-pending">${copy.pending}</p>`;
    return `          <article class="app-card" id="${escape(app.id)}">
            ${appIcon(app, 'app-icon', index < 2 ? '' : ' loading="lazy"')}
            <div class="card-content">
              <p class="category">${escape(category)}</p>
              <h3>${escape(title)}</h3>
              <p class="app-description">${escape(description)}</p>
              ${action}
            </div>
          </article>`;
  }).join('\n');
}

function guideSection(faq, language) {
  if (!faq?.length) return '';
  return `
      <section class="guide" aria-labelledby="guide-title">
        <div class="section-heading"><h2 id="guide-title">${labels[language].guide}</h2></div>
        <div class="guide-grid">
${faq.map(({ question, answer }) => `          <article><h3>${escape(question)}</h3><p>${escape(answer)}</p></article>`).join('\n')}
        </div>
      </section>`;
}

export function renderPage(catalog, language, styleVersion) {
  const { site, apps } = catalog;
  const locale = site.locales[language];
  const copy = labels[language];
  const other = language === 'en' ? 'zh-CN' : 'en';
  const canonical = absolute(site, locale.path);
  const title = escape(locale.title);
  const description = escape(locale.description);
  const name = escape(locale.name);
  const author = escape(site.author.name);
  const profileUrl = escape(site.author.url);
  const image = escape(absolute(site, cover));
  const alternateLinks = Object.entries(alternateUrls(site)).map(([lang, url]) =>
    `  <link rel="alternate" hreflang="${lang}" href="${escape(url)}">`).join('\n');
  const jsonLd = JSON.stringify(schema(catalog, language)).replaceAll('<', '\\u003c');
  const heroIcons = ['iscreenshot', 'itrans', 'disksweep'].map((id, index) => {
    const app = apps.find((item) => item.id === id);
    const priority = index === 0 ? ' fetchpriority="high"' : '';
    return `          ${appIcon(app, 'hero-icon', priority)}`;
  }).join('\n');
  return `<!doctype html>
<html lang="${language}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <meta name="theme-color" content="#fafbfc" media="(prefers-color-scheme: light)">
  <meta name="theme-color" content="#0a0d12" media="(prefers-color-scheme: dark)">
  <title>${title}</title>
  <meta name="description" content="${description}">
  <meta name="author" content="${author}">
  <meta property="og:type" content="website">
  <meta property="og:locale" content="${language === 'en' ? 'en_US' : 'zh_CN'}">
  <meta property="og:locale:alternate" content="${language === 'en' ? 'zh_CN' : 'en_US'}">
  <meta property="og:site_name" content="${name}">
  <meta property="og:title" content="${title}">
  <meta property="og:description" content="${description}">
  <meta property="og:url" content="${escape(canonical)}">
  <meta property="og:image" content="${image}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:image:alt" content="${copy.socialImage}">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="canonical" href="${escape(canonical)}">
${alternateLinks}
  <link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
  <link rel="stylesheet" href="styles.css?v=${styleVersion}">
  <script type="application/ld+json">${jsonLd}</script>
  <script defer src="https://umami.cduyzh.top/script.js" data-website-id="d0566683-8dc0-4c5d-8891-1f20842751fe"></script>
</head>
<body>
  <a class="skip-link" href="#collection-title">${copy.skip}</a>
  <div class="page-shell">
    <header class="site-header">
      <a class="wordmark" href="${localHref(locale.path)}">${author}<span> / apps</span></a>
      <nav aria-label="${copy.navigation}">
        <a href="#apps">${copy.apps}</a>
        <a href="${profileUrl}">${copy.profile} ${arrow}</a>
        <a class="language-link" href="${localHref(site.locales[other].path)}" hreflang="${other}" lang="${other}">${copy.language}</a>
      </nav>
    </header>
    <main id="top">
      <section class="hero" aria-labelledby="hero-title">
        <div class="hero-copy">
          <h1 id="hero-title">${escape(locale.heading)}</h1>
          <p class="hero-description">${escape(locale.intro)}</p>
          <a class="primary-link" href="#apps">${copy.apps} <span aria-hidden="true">↓</span></a>
        </div>
        <div class="hero-art" aria-hidden="true">
${heroIcons}
        </div>
      </section>
      <section class="collection" id="apps" aria-labelledby="collection-title">
        <div class="section-heading"><h2 id="collection-title" tabindex="-1">${copy.collection}</h2></div>
        <div class="app-grid">
${appCards(apps, language)}
        </div>
      </section>${guideSection(locale.faq, language)}
    </main>
  </div>
  <footer class="site-footer">
    <div class="footer-inner">
      <a class="footer-brand" href="#top">${author} / apps</a>
      <div class="footer-links">
        <a href="${profileUrl}">${copy.profile} ${arrow}</a>
        <a href="${escape(site.author.githubUrl)}">GitHub ${arrow}</a>
      </div>
    </div>
  </footer>
</body>
</html>
`;
}

export function renderSitemap(site) {
  const alternates = Object.entries(alternateUrls(site)).map(([lang, url]) =>
    `    <xhtml:link rel="alternate" hreflang="${lang}" href="${escape(url)}"/>`).join('\n');
  const entries = Object.values(site.locales).map(({ path }) =>
    `  <url>\n    <loc>${escape(absolute(site, path))}</loc>\n${alternates}\n  </url>`).join('\n');
  return `<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">
${entries}
</urlset>
`;
}

export function renderRobots(site) {
  const maps = ['/sitemap.xml', ...site.productSitemaps];
  return `User-agent: *\nAllow: /\n\n${maps.map((path) => `Sitemap: ${absolute(site, path)}`).join('\n')}\n`;
}

export function renderDiscovery({ site, apps }, full = false) {
  const intro = `# ${site.locales.en.name}\n\n> ${site.locales.en.description}\n\n`;
  const catalogLinks = `## Catalog\n\n${Object.values(site.locales).map((locale) =>
    `- [${locale.name}](${absolute(site, locale.path)}): ${locale.description}`).join('\n')}\n`;
  const details = Object.keys(site.locales).map((language) => {
    const entries = apps.map((app) => {
      const { title, description } = app.locales[language];
      const url = appUrl(app, language);
      return `- ${url ? `[${title}](${url})` : title}: ${description}`;
    });
    return `## ${language === 'en' ? 'Mac apps' : 'Mac 应用'}\n\n${entries.join('\n')}\n`;
  });
  const sitemap = absolute(site, '/sitemap.xml');
  const links = `## ${full ? 'Sources' : 'Optional'}\n\n- [Developer profile](${site.author.url})\n- [Portal sitemap](${sitemap})\n${full ? '' : `- [Bilingual app catalog](${absolute(site, '/llms-full.txt')})\n`}`;
  return [intro.trimEnd(), catalogLinks.trimEnd(), ...details.slice(0, full ? 2 : 1).map((part) => part.trimEnd()), links].join('\n\n');
}

export function renderEnglishRedirect(site) {
  return `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="refresh" content="0; url=./">
  <link rel="canonical" href="${escape(site.baseUrl)}">
  <title>${escape(site.locales.en.name)}</title>
</head>
<body><p>The English page has moved to <a href="./">the homepage</a>.</p></body>
</html>
`;
}
