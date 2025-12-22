import { define } from 'odoo-typescript/17.0'
import { logger } from './log'

const exports = define({
  name: '@cloud_link/loader',
  deps: {
    owl: '@odoo/owl',
    assets: '@web/core/assets',
  },
  factory({ owl, assets }) {
    const { Component, xml } = owl
    const { LazyComponent } = assets

    class Loader extends Component {
      static components = { LazyComponent }
      static template = xml`<LazyComponent bundle="'cloud_link.assets'" Component="'Vuefinder'" props="props"/>`

      setup() {
        logger?.debug('Loader.props', this.props)
      }
    }

    // registry.category('actions').add('cloud_link.load', Loader)

    return { Loader }
  },
})

declare module 'odoo-typescript/17.0' {
  export interface Modules {
    '@cloud_link/loader': Awaited<typeof exports>
  }
}
