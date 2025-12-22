import { define, require as odooRequire } from 'odoo-typescript/17.0'
import { createApp, h, resolveComponent } from 'vue'
import 'vuefinder/dist/style.css'
import Vuefinder from 'vuefinder/dist/vuefinder'
import { FEATURE_ALL_NAMES, FEATURES } from 'vuefinder/dist/features'
import { logger } from '@/log'

export type Selection = { type: 'dir' | 'file'; path: string }[]

export interface VuefinderProps {
  features?: string[]
  onError?: (e: any) => void
  onSelect?: (selection: Selection) => void
  'onUpdate:path'?: (path: string) => void
  style?: any
  path?: string
}

const vueApp = (props: VuefinderProps = {}) => {
  const app = createApp({
    setup() {
      logger?.debug('vueApp.setup()', props)
      const { csrf_token } = odoo
      const exclude: string[] = [FEATURES.FULL_SCREEN]
      const { session } = odooRequire('@web/session')

      const mergedProps = {
        request: {
          baseUrl: window.location.origin + '/cl_link/',
          params: { csrf_token: csrf_token },
        },
        features: [...FEATURE_ALL_NAMES.filter((feat: string) => !exclude.includes(feat))],
        style: {
          height: '100%',
        },
        theme: 'light',
        persist: false,
        loadingIndicator: 'linear',
        maxFileSize: '500mb',
        showThumbnails: session.cloudlink?.show_thumbnails ?? false,
        ...props,
      }
      return () => h(resolveComponent('vue-finder'), mergedProps)
    },
  })
  app.use(Vuefinder)
  return app
}

const exports = define({
  name: '@cloud_link/components/Vuefinder',
  deps: {
    owl: '@odoo/owl',
    rpc: '@web/core/network/rpc_service',
    reg: '@web/core/registry',
  },
  factory({ owl, rpc, reg: { registry } }) {
    const { Component, xml, onMounted } = owl

    class Owlfinder extends Component {
      static template = xml`<div id="owlfinder" style="height: 100%">Owlfinder</div>`

      static props = {
        vuefinderProps: { type: Object, optional: true },
      }

      setup() {
        const env = this.env

        logger?.debug('Owlfinder.setup()')
        logger?.debug('Owlfinder.props', this.props)
        onMounted(() => {
          logger?.debug('Owlfinder.onMounted()')
          vueApp({
            onError: (e: any) => {
              if (!e.error) {
                return
              }
              logger?.debug(env, e)

              const errName = e.error.data?.name
              if (
                errName == 'odoo.addons.cloud_link.errors.DriveNotFound' ||
                errName == 'fs.errors.ResourceNotFound'
              ) {
                window.location.href = '/web#action=cloud_link.action_explorer'
                return
              }

              throw rpc.makeErrorFromResponse(e.error)
            },
            ...this.props.vuefinderProps,
          }).mount('#owlfinder')
        })
      }
    }

    registry.category('lazy_components').add('Vuefinder', Owlfinder)
    return { Owlfinder }
  },
})

declare module 'odoo-typescript/17.0' {
  export interface Modules {
    '@cloud_link/components/Vuefinder': Awaited<typeof exports>
  }
}
