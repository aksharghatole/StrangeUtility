export function launchLinks(registry) {
  if (!Array.isArray(registry)) return [];

  return registry.flatMap((app) => {
    if (!app || typeof app.id !== 'string' || typeof app.name !== 'string' || app.status === 'queued') return [];

    const rawDescription = typeof app.description === 'string' ? app.description.trim() : '';
    const description = rawDescription.length > 140 ? `${rawDescription.slice(0, 137).trimEnd()}…` : rawDescription;

    if (typeof app.path === 'string' && app.path === `apps/${app.id}/`) {
      return [{ name: app.name, description: description || 'Open this app.', href: app.path }];
    }

    if (typeof app.existingUrl === 'string') {
      try {
        const url = new URL(app.existingUrl);
        if (url.protocol === 'https:') return [{ name: app.name, description: description || 'Open this app.', href: url.href }];
      } catch {
        // Invalid or unsafe destinations are not app launch links.
      }
    }

    return [];
  });
}

// Product focus is opt-in: new registry entries must not become standalone products automatically.
export const ACTIVE_PRODUCTS = Object.freeze(['paperwork', 'blind', 'devicebridge']);

export function activeProductLinks(registry) {
  if (!Array.isArray(registry)) return [];
  return launchLinks(registry.filter(app => app && ACTIVE_PRODUCTS.includes(app.id)));
}

export async function renderPortal(doc = document, request = fetch) {
  const list = doc.querySelector('#apps');
  const message = doc.querySelector('#message');

  try {
    const response = await request(new URL('../registry.json', import.meta.url));
    if (!response.ok) throw new Error('Registry unavailable');

    const registry = await response.json();
    const links = activeProductLinks(registry);
    // Never replace usable built-in links with missing, repeated or invalid products.
    if (!Array.isArray(registry) || ACTIVE_PRODUCTS.some(id => registry.filter(app => app?.id === id).length !== 1) || links.length !== ACTIVE_PRODUCTS.length) throw new Error('Incomplete registry');
    const current = [...list.querySelectorAll('.app-card')].map(card => ({
      name: card.querySelector('.launch-link').firstChild.textContent,
      description: card.querySelector('.app-description').textContent,
      href: card.querySelector('.launch-link').getAttribute('href')
    }));
    // The built-in HTML is the reviewed launch destination list. A mixed-version
    // deployment or registry-only edit must not silently redirect an app.
    if (current.length !== links.length || links.some((app, index) =>
      app.name !== current[index].name || app.href !== current[index].href)) {
      throw new Error('Registry launch destinations differ from the built-in links');
    }
    message.hidden = true;
    if (JSON.stringify(current) === JSON.stringify(links)) return;
    const fragment = doc.createDocumentFragment();
    for (const app of links) {
      const card = doc.createElement('article');
      card.className = 'app-card';
      const link = doc.createElement('a');
      link.className = 'launch-link';
      link.href = app.href;
      link.textContent = app.name;

      const arrow = doc.createElement('span');
      arrow.className = 'arrow';
      arrow.setAttribute('aria-hidden', 'true');
      arrow.textContent = '↗';
      link.append(arrow);

      const description = doc.createElement('p');
      description.className = 'app-description';
      description.textContent = app.description;

      card.append(link, description);
      fragment.append(card);
    }

    list.replaceChildren(fragment);
  } catch {
    message.hidden = false;
    message.textContent = 'Using the built-in launch links. The live registry is unavailable or does not match this page.';
  }
}

if (typeof document !== 'undefined') renderPortal();
