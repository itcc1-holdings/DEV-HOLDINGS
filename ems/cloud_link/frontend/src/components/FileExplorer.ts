import { define } from 'odoo-typescript/17.0'
import { logger } from '../log'
import type { routerService } from 'odoo-typescript/17.0/dist/addons/web/core/browser/router_service'
import type { VuefinderProps } from './Vuefinder'

define({
  name: '@cloud_link/components/FileExplorer',
  deps: {
    owl: '@odoo/owl',
    hooks: '@web/core/utils/hooks',
    loader: '@cloud_link/loader',
    reg: '@web/core/registry',
  },
  factory({ owl, hooks, loader, reg }) {
    const { Component, xml } = owl
    const { registry } = reg

    class FileExplorer extends Component {
      static components = { LazyVuefinder: loader.Loader }
      static template = xml`<LazyVuefinder vuefinderProps="vuefinderProps" />`

      vuefinderProps!: VuefinderProps

      setup() {
        const router: ReturnType<typeof routerService.start> = hooks.useService('router')

        // lock path, otherwise it is going to be replaced by:
        // https://github.com/odoo/odoo/blob/3613fec5274eeb58542f077aa5be5f1382cc0a14/addons/web/static/src/webclient/actions/action_service.js#L1431
        const path = router.current.hash?.cl_path
        if (path) {
          router.pushState({ cl_path: path } as any, { lock: true })
        }
        this.vuefinderProps = {
          path: path,
          'onUpdate:path': (path: string) => {
            logger?.debug('pushState', { path })
            router.pushState({ cl_path: path } as any, { lock: true })
          },
        }
      }
    }

    registry.category('actions').add('cloud_link.file_explorer', FileExplorer)

    return { FileExplorer }
  },
})
