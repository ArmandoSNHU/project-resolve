// Playwright callback for the local synthetic lab. Never returns passwords/tokens.
async (page) => {
  let captured;
  const listener = request => {
    if (request.url() === 'https://localhost:8443/api/v1/me') {
      const header = request.headers().authorization;
      if (header) captured = header.replace('Bearer ', '');
    }
  };
  page.on('request', listener);
  const tokens = {};
  try {
    for (const [name, key] of [['northstar-admin', 'token'], ['cedar-member', 'cedar_token']]) {
      if (await page.getByRole('button', {name:/sign out/i}).count()) {
        await page.getByRole('button', {name:/sign out/i}).click();
        await page.waitForTimeout(600);
      }
      captured = undefined;
      await page.goto('https://localhost:8443/');
      await page.getByRole('button', {name:'Sign in with Keycloak'}).click();
      await page.waitForSelector('#username');
      if (new URL(page.url()).origin !== 'https://localhost:8443') throw Error('Origin');
      await page.evaluate(() => {
        const input = document.createElement('input'); input.type = 'file';
        input.id = 'resolve-fixture-input'; input.hidden = true; document.body.appendChild(input);
      });
      await page.locator('#resolve-fixture-input').setInputFiles('D:/FDE/Project-Resolve/secrets/identity/users.json');
      await page.evaluate(async name => {
        const input = document.querySelector('#resolve-fixture-input');
        const values = JSON.parse(await input.files[0].text());
        document.querySelector('#username').value = name;
        document.querySelector('#password').value = values[name]; input.remove();
      }, name);
      await page.locator('#kc-login').click();
      await page.waitForURL('https://localhost:8443/');
      await page.waitForTimeout(700);
      if (!captured) throw Error('Missing access token');
      tokens[key] = captured;
    }
    const pending = page.waitForEvent('download');
    await page.evaluate(values => {
      const link = document.createElement('a');
      link.href = URL.createObjectURL(new Blob([JSON.stringify(values)], {type:'application/json'}));
      link.download = 'tool-tokens.json'; link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 1000);
    }, tokens);
    const download = await pending;
    await download.saveAs('D:/FDE/Project-Resolve/secrets/identity/tool-tokens.json');
    await download.delete();
    return {handoffSaved:true, credentialsReturned:false};
  } catch {
    await page.goto('https://localhost:8443/').catch(() => {});
    return {handoffSaved:false, detailsWithheld:true};
  } finally {
    page.off('request', listener); captured = undefined;
    delete tokens.token; delete tokens.cedar_token;
  }
}
