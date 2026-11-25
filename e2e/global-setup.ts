export default async function waitForApp() {
  const base = process.env.BASE_URL ?? "http://gateway:8080";
  for (let attempt = 0; attempt < 120; attempt++) {
    const [api, web] = await Promise.all(
      ["/api/health", "/"].map((path) =>
        fetch(base + path).then(
          (r) => r.ok,
          () => false,
        ),
      ),
    );
    if (api && web) return;
    await new Promise((resolve) => setTimeout(resolve, 1000));
  }
  throw new Error(`The app at ${base} did not come up within two minutes.`);
}
