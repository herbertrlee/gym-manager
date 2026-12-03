import { defineConfig } from '@hey-api/openapi-ts'

// Generates a typed client from the backend's OpenAPI spec.
// Regenerate the spec with `just openapi` after changing the API.
export default defineConfig({
  input: './openapi.json',
  output: 'src/client',
  plugins: ['@hey-api/client-fetch', '@tanstack/react-query'],
})
