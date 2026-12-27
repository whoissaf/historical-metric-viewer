import { resetSeed } from './fixtures/seed';

export default async function globalSetup() {
  const baseURL = process.env.BASE_URL ?? 'http://localhost:3000';
  await resetSeed(baseURL);
}
