// KH: click test of Kochheft's main flows (v1.14) against a fresh installation: the first sign-in with its dialogs, a
// pasted text with two dishes becoming two drafts and a recipe without AI (D106, D110), a photo without AI and its note,
// a recipe photo in the large view, cook mode, pictures at a step (D120), a recipe without a network, an update while
// someone types, the shopping list and the cookbook PDF.
// Runs in CI (kh-ci.yml, job e2e); the recipes are self-written. Labels match English or German, the installation's
// language decides.
import { readFile } from 'node:fs/promises';
import path from 'node:path';
import { test, expect, Page } from '@playwright/test';

// a failing step leaves a picture in the CI report
test.use({ screenshot: 'only-on-failure' });

// self-made picture of the ops test data (64 × 64 PNG)
const IMAGE = path.join(__dirname, '..', '..', 'kh', 'ops', 'testdata', 'test-image.png');

const username = "changeme@example.com";
const password = "MyPassword";

const TWO_DISHES = `Zwei schnelle Gerichte:

Testpfannkuchen
Für 2 Personen
Zutaten:
200 g Mehl
2 Eier
300 ml Milch
Zubereitung:
1. Mehl, Eier und Milch glatt rühren.
2. In einer heißen Pfanne goldbraun backen.

Testsalat
Für 1 Portion
Zutaten:
1 Gurke
2 EL Joghurt
Zubereitung:
1. Gurke in Scheiben schneiden.
2. Mit Joghurt mischen.`;

/** Signs in through the API; the session cookie counts for the page too. */
async function signIn(page: Page) {
    const login = await page.request.post('/api/auth/token', { form: { username, password } });
    expect(login.ok()).toBeTruthy();
}

/** Opens the inbox with its form: with drafts waiting it sits folded under "Add recipe"; without any it opens by itself
 * once they are loaded. */
async function openAddForm(page: Page) {
    await page.goto('/g/home/drafts');
    await page.waitForLoadState('networkidle');
    const add = page.locator('.v-expansion-panel-title', { hasText: /^(Add recipe|Rezept hinzufügen)$/ });
    if ((await add.getAttribute('aria-expanded')) !== 'true') await add.click();
}

/** A recipe made through the API with three ingredients and two steps. */
async function makeRecipe(page: Page, name: string): Promise<string> {
    const slug = await (await page.request.post('/api/recipes', { data: { name } })).json();
    const recipe = await (await page.request.get(`/api/recipes/${slug}`)).json();
    const changed = await page.request.put(`/api/recipes/${slug}`, {
        data: {
            ...recipe,
            recipeIngredient: [{ note: '200 g Mehl' }, { note: '2 Eier' }, { note: '300 ml Milch' }],
            recipeInstructions: [{ text: 'Mehl, Eier und Milch glatt rühren.' }, { text: 'In der Pfanne backen.' }],
        },
    });
    expect(changed.ok()).toBeTruthy();
    return slug;
}

test('the first sign-in leads through setup, tour and questions to the start page', async ({ page }) => {
    await page.goto('/login');
    await page.getByLabel(/^(Email or Username|E-Mail oder Benutzername)$/).fill(username);
    await page.getByLabel(/^(Password|Passwort)$/).fill(password);
    await page.getByRole('button', { name: /^(Login|Anmeldung)$/ }).click();
    await page.getByText(/already set up|schon alles eingerichtet/).click();

    const tour = page.getByText(/^(Welcome to|Willkommen bei) /);
    await expect(tour).toBeVisible();
    await page.getByRole('button', { name: /^(Skip|Überspringen)$/ }).click();
    await expect(tour).toBeHidden();

    // the tour is followed by the question about intolerances, and on some devices by the setup question
    await expect(page.getByText(/^(Is there anything you cannot eat\?|Verträgst du etwas nicht\?)$/)).toBeVisible();
    await page.getByRole('button', { name: /^(Skip|Überspringen)$/ }).click();
    const noThanks = page.getByRole('button', { name: /^(No, thanks|Nein, danke)$/ });
    if (await noThanks.isVisible({ timeout: 3000 }).catch(() => false)) await noThanks.click();

    await expect(page).toHaveURL(/\/g\/home/);
    await expect(page.getByRole('dialog')).toHaveCount(0);
    // the skipped tour stays skipped (it used to fail when the news were marked at the same time)
    const status = await (await page.request.get('/api/kh/onboarding/me')).json();
    expect(status.tour).toBe(false);
});

test('a pasted text with two dishes becomes two drafts, and one becomes a recipe', async ({ page }) => {
    await signIn(page);
    await page.goto('/g/home/drafts');
    await page.getByRole('button', { name: /^Text$/ }).click();
    await page.getByLabel(/^(Recipe text|Rezepttext)$/).fill(TWO_DISHES);
    await page.getByRole('button', { name: /^(Submit|Absenden)$/ }).click();

    await expect(page.getByText(/^(Ready for review|Bereit zur Prüfung)$/)).toHaveCount(2, { timeout: 20000 });
    await expect(page.getByText('Testsalat').first()).toBeVisible();
    await page.getByText('Testpfannkuchen').first().click();
    await expect(page.getByText(/(held|kamen) 2 (recipes|Rezepte)/)).toBeVisible();
    await page.getByRole('button', { name: /^(Save|Übernehmen)$/ }).click();

    await expect(page).toHaveURL(/\/g\/home\/r\/testpfannkuchen/);
    await expect(page.getByText('In einer heißen Pfanne goldbraun backen.').first()).toBeVisible();
});

test('a photo without AI lands in the inbox with a clear note', async ({ page }) => {
    await signIn(page);
    await openAddForm(page);
    // the photo button opens the camera or photo library right away
    const chooser = page.waitForEvent('filechooser');
    await page.getByRole('button', { name: /^(Photo or screenshot|Foto oder Screenshot)$/ }).click();
    await (await chooser).setFiles(IMAGE);
    await page.getByRole('button', { name: /^(Submit|Absenden)$/ }).click();

    await expect(page.getByText(/^(No AI set up: Group Settings → AI Providers|Keine KI eingerichtet: Gruppen-Einstellungen → KI-Anbieter)$/).first())
        .toBeVisible({ timeout: 20000 });
});

test('a recipe photo opens large and closes again', async ({ page }) => {
    await signIn(page);
    const name = `Fototest ${Date.now()}`;
    const slug = await makeRecipe(page, name);
    try {
        const upload = await page.request.put(`/api/recipes/${slug}/image`, {
            multipart: {
                image: { name: 'test-image.png', mimeType: 'image/png', buffer: await readFile(IMAGE) },
                extension: 'png',
            },
        });
        expect(upload.ok()).toBeTruthy();
        await page.goto(`/g/home/r/${slug}`);
        await page.getByRole('img', { name }).first().click();
        const close = page.getByRole('button', { name: /^(Close|Schließen)$/ });
        await expect(close).toBeVisible();
        await close.click();
        await expect(close).toBeHidden();
    }
    finally {
        await page.request.delete(`/api/recipes/${slug}`);
    }
});

test('cook mode walks through the steps', async ({ page }) => {
    await signIn(page);
    const slug = await makeRecipe(page, `Kochtest ${Date.now()}`);
    try {
        await page.goto(`/g/home/r/${slug}`);
        await page.getByRole('button', { name: /^(Start cooking|Kochen starten)$/ }).click();
        await expect(page.getByText(/^(Step 1 of 2|Schritt 1 von 2)$/)).toBeVisible();
        await page.getByRole('button', { name: /^(Next|Weiter)$/ }).click();
        await expect(page.getByText(/^(Step 2 of 2|Schritt 2 von 2)$/)).toBeVisible();
    }
    finally {
        await page.request.delete(`/api/recipes/${slug}`);
    }
});

test('a step gets a drawing and an own photo while cooking, and another photo in the editor', async ({ page }) => {
    await signIn(page);
    const slug = await makeRecipe(page, `Bildertest ${Date.now()}`);
    try {
        await page.goto(`/g/home/r/${slug}?cook=true`);
        await page.getByRole('button', { name: /^(Add a picture|Bild hinzufügen)$/ }).click();
        await page.getByRole('button', { name: /^(Fold in|Unterheben)$/ }).click();
        const change = page.getByRole('button', { name: /^(Change pictures|Bilder ändern)$/ });
        await change.click();
        const choosePhoto = async () => {
            const chooser = page.waitForEvent('filechooser');
            await page.getByRole('button', { name: /^(Take or choose a photo|Eigenes Foto aufnehmen)/ }).click();
            await (await chooser).setFiles(IMAGE);
        };
        await choosePhoto();
        // both are saved at once, so they are there after a new start of the page, and both files arrive
        const pictures = page.locator('.kh-cook .kh-pictures img');
        await expect(pictures).toHaveCount(2);
        await page.reload();
        await expect(pictures).toHaveCount(2);
        for (const picture of await pictures.all()) {
            await expect.poll(() => picture.evaluate((img: HTMLImageElement) => img.naturalWidth)).toBeGreaterThan(0);
        }
        // the editor: the photo goes with its file, and "Save" waits for the new one, which takes its time here
        const saved = async () => {
            const { assets, recipeInstructions } = await (await page.request.get(`/api/recipes/${slug}`)).json();
            return { files: assets.map((asset: { fileName: string }) => asset.fileName), text: recipeInstructions[0].text };
        };
        const first = (await saved()).files[0];
        await page.route(/\/assets$/, async (route) => {
            await new Promise(done => setTimeout(done, 1500));
            await route.continue();
        });
        await page.goto(`/g/home/r/${slug}?edit=true`);
        await change.click();
        const remove = page.getByRole('dialog').getByRole('button', { name: /^(Remove|Entfernen)$/ });
        await remove.last().click(); // the photo, behind the drawing; it asks once more
        await remove.last().click();
        await choosePhoto();
        await page.getByRole('button', { name: /^(Save|Speichern)$/ }).first().click();
        await expect.poll(async () => {
            const { files, text } = await saved();
            return [files.length, files[0] !== first, text.includes(files[0]), text.match(/<img/g)?.length];
        }).toEqual([1, true, true, 2]);
    }
    finally {
        await page.request.delete(`/api/recipes/${slug}`);
    }
});

test('a recipe opened before is there without a network', async ({ page, context }) => {
    test.slow(); // the service worker loads the whole app before it takes over
    await signIn(page);
    const slug = await makeRecipe(page, `Offlinetest ${Date.now()}`);
    const loaded = page.getByRole('button', { name: /^(Start cooking|Kochen starten)$/ });
    try {
        await page.goto(`/g/home/r/${slug}`);
        await page.evaluate(async () => { await navigator.serviceWorker.ready; });
        await page.reload(); // the first visit came before the service worker, this one is kept
        await expect(loaded).toBeVisible();
        await context.setOffline(true);
        await page.goto(`/g/home/r/${slug}`);
        await expect(loaded).toBeVisible();
        await page.goto('/'); // where the app's icon leads
        await expect(page).toHaveURL(/\/g\/home/);
    }
    finally {
        await context.setOffline(false);
        await page.request.delete(`/api/recipes/${slug}`);
    }
});

test('an update waits until the app is closed and leaves a half-typed recipe alone', async ({ page }) => {
    test.slow(); // see above
    await signIn(page);
    await openAddForm(page);
    await page.getByRole('button', { name: /^Text$/ }).click();
    const text = page.getByLabel(/^(Recipe text|Rezepttext)$/);
    await text.fill('Half a recipe');
    const waits = await page.evaluate(async () => {
        const pause = (ms: number) => new Promise(resolve => setTimeout(resolve, ms));
        await navigator.serviceWorker.ready;
        const registration = await navigator.serviceWorker.register('/sw.js?new'); // another address counts as a new version
        while (registration.installing) await pause(100);
        await pause(3000); // one that does not wait has taken over and reloaded the page by now
        return !!registration.waiting;
    });
    expect(waits).toBe(true);
    await expect(text).toHaveValue('Half a recipe');
});

test('a recipe goes onto the shopping list', async ({ page }) => {
    await signIn(page);
    const slug = await makeRecipe(page, `Einkaufstest ${Date.now()}`);
    const list = await (await page.request.post('/api/households/shopping/lists', { data: { name: 'Testliste' } })).json();
    try {
        await page.goto(`/g/home/r/${slug}`);
        await page.getByRole('button', { name: /^(Add to shopping list|Auf die Einkaufsliste)$/ }).click();
        // with one list the dialog goes straight to the ingredients
        await page.getByRole('button', { name: /^(Add to List|Zur Einkaufsliste hinzufügen)$/ }).click();
        await page.goto('/einkauf');
        // a tile per line: the name and the amount with its unit below, also while the installation has no units yet
        await expect(page.getByText('Mehl', { exact: true })).toBeVisible();
        await expect(page.getByText('200 g', { exact: true })).toBeVisible();
    }
    finally {
        await page.request.delete(`/api/households/shopping/lists/${list.id}`);
        await page.request.delete(`/api/recipes/${slug}`);
    }
});

test('a cookbook becomes a PDF, also with bleed for a print shop', async ({ page }) => {
    test.setTimeout(90000); // the server renders the PDF
    await signIn(page);
    const { flags } = await (await page.request.get('/api/kh/addons')).json();
    await page.request.put('/api/kh/addons', { data: { ...flags, books: true } });
    const slug = await makeRecipe(page, `Buchtest ${Date.now()}`);
    const book = await (await page.request.post('/api/households/cookbooks', {
        data: { name: `Testbuch ${Date.now()}`, queryFilterString: '' },
    })).json();
    try {
        await page.goto(`/g/home/kochbuch/${book.slug}`);
        await page.getByLabel(/print shop|Druckerei/).check();
        const download = page.waitForEvent('download', { timeout: 60000 });
        await page.getByRole('button', { name: /^(Download as PDF|Als PDF herunterladen)$/ }).click();
        const file = await download;
        expect(file.suggestedFilename()).toMatch(/\.pdf$/);
        expect((await readFile(await file.path())).subarray(0, 5).toString()).toBe('%PDF-');
    }
    finally {
        await page.request.delete(`/api/households/cookbooks/${book.id}`);
        await page.request.delete(`/api/recipes/${slug}`);
        await page.request.put('/api/kh/addons', { data: flags });
    }
});
