export {}

interface Odoo {
  csrf_token: string
}

declare global {
  // eslint-disable-next-line no-var
  var odoo: Odoo
}
