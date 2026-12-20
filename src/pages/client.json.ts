export function GET() {
  const tag = process.env.MING_TAG || 'ming-v0.1.21'
  const prefix = `https://github.com/ca-x/minghub-web/releases/download/${tag}/`
  const urls: string[] = JSON.parse(process.env.RELEASE_URLS || '[]')
  const files = urls.filter(url => url.startsWith(prefix)).map(url => url.slice(prefix.length))
  return Response.json({ tag, files })
}
