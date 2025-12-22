import type { Selection, VuefinderProps } from '@/components/Vuefinder'
import { logger } from '@/log'
import { define } from 'odoo-typescript/17.0'
import type { dialogService } from 'odoo-typescript/17.0/dist/addons/web/core/dialog/dialog_service'

define({
  name: '@cloud_link/views/fields/file_chooser',
  deps: {
    text: '@web/views/fields/text/text_field',
    reg: '@web/core/registry',
    i18n: '@web/core/l10n/translation',
    parsers: '@web/views/fields/parsers',
    owl: '@odoo/owl',
    hooks: '@web/core/utils/hooks',
    dialog: '@web/core/dialog/dialog',
    dialogs: '@web/core/confirmation_dialog/confirmation_dialog',
    loader: '@cloud_link/loader',
  },
  factory({ text, reg, i18n, parsers, owl, hooks, dialog, loader, dialogs: { AlertDialog } }) {
    const { TextField } = text
    const { registry } = reg
    const { _t } = i18n
    const { parseInteger } = parsers
    const { useService } = hooks
    const { Dialog } = dialog

    class FileChooser extends owl.Component {
      static template = 'cloud_link.FileChooser'
      static components = { Dialog, LazyVuefinder: loader.Loader }

      static props = {
        title: {
          type: String,
          optional: true,
        },
        multiple: {
          type: Boolean,
          optional: true,
        },
        type: {
          type: String, // [undefined, 'dir', 'file']
          optional: true,
        },
        confirmLabel: {
          type: String,
          optional: true,
        },
        cancelLabel: {
          type: String,
          optional: true,
        },
        close: Function,
        onSelect: Function,
        path: String,
      }

      static defaultProps = {
        multiple: false,
        type: 'file',
        confirmLabel: _t('Select'),
        cancelLabel: _t('Cancel'),
      }

      vuefinderProps!: VuefinderProps
      state!: {
        selected: Selection
      }

      path!: string

      setup() {
        this.path = this.props.path

        this.vuefinderProps = {
          features: ['search', 'language', 'newfolder'],
          onSelect: this.onSelect.bind(this),
          'onUpdate:path': (path) => {
            this.path = path
          },
          style: {
            height: '400px',
          },
          path: this.props.path,
        }

        this.state = owl.useState({
          selected: [{ type: 'dir', path: this.path }],
        })
      }

      get title() {
        const type = this.props.type
        if (type == 'dir') {
          return _t('Choose directory')
        }
        if (type == 'file') {
          return _t('Choose file')
        }
        return _t('File Chooser')
      }

      onSelect(selection: Selection) {
        logger?.debug('FileChooser.onSelect()', selection)
        if (selection.length == 0 && this.props.type == 'dir') {
          // return current path
          selection = [{ type: 'dir', path: this.path }]
        }

        if (this.props.type) {
          selection = selection.filter((item) => item.type == this.props.type)
        }

        if (!this.props.multiple) {
          selection = selection.slice(0, 1)
        }

        this.state.selected = selection
      }

      get itemSelected() {
        return this.state.selected.length > 0
      }

      confirm() {
        this.props.onSelect?.call(this, this.state.selected)
        this.props.close()
      }

      cancel() {
        this.props.close()
      }
    }

    class FileChooserField extends TextField {
      static template = 'cloud_link.FileChooserField'
      static components = { ...TextField.components, FileChooser }

      static props = {
        ...TextField.props,
        driveField: String,
        type: {
          type: String,
          optional: true,
        },
      }

      static defaultProps = {
        ...TextField.defaultProps,
        type: 'file',
      }

      dialog!: ReturnType<(typeof dialogService)['start']>

      setup() {
        super.setup()
        this.dialog = useService('dialog')
      }

      get record() {
        return this.props.record
      }

      get data() {
        return this.record.data
      }

      get adapter(): string | undefined {
        const a = this.data[this.props.driveField]
        if (Array.isArray(a) && a.length >= 2) {
          return a[1]
        }
      }

      get path(): string {
        const p: string = this.data[this.props.name] ?? '/'
        return p[0] == '/' ? p : '/' + p
      }

      openFileChooser() {
        if (!this.adapter) {
          this.dialog.add(AlertDialog, {
            title: _t('ValidationError'),
            body: _t('Please select a Drive first'),
          })
          return
        }

        logger?.debug('FileChooserField.openFileChooser()', this)
        const onSelect = this.onSelect.bind(this)

        this.dialog.add(FileChooser, {
          type: this.props.type ?? 'dir',
          onSelect,
          path: `${this.adapter}://`,
        })
        // this.dialog.add(dialogs.AlertDialog, {
        //   body: _t('AlertDialog'),
        // })
      }

      onSelect(selection: Selection) {
        logger?.debug('FileChooserField.onSelect()', selection)
        const path = selection[0].path.split(':/')[1] ?? '/'
        this.record.update({ [this.props.name]: path })
      }
    }

    const fileChooserField = {
      component: FileChooserField,
      displayName: _t('File Chooser'),
      supportedOptions: [
        {
          label: _t('Enable line breaks'),
          name: 'line_breaks',
          type: 'boolean',
          default: true,
        },
      ],
      supportedTypes: ['text'],
      extractProps: ({ attrs, options }: any) => {
        if (!options?.driveField) {
          throw new Error('options.driveField is required')
        }

        return {
          placeholder: attrs.placeholder,
          dynamicPlaceholder: options?.dynamic_placeholder || false,
          dynamicPlaceholderModelReferenceField:
            options?.dynamic_placeholder_model_reference_field || '',
          rowCount: attrs.rows && parseInteger(attrs.rows),
          lineBreaks: options?.line_breaks !== undefined ? Boolean(options.line_breaks) : true,
          driveField: options?.driveField,
          type: options?.type,
        }
      },
    }

    registry.category('fields').add('cloud_link_file_chooser', fileChooserField)

    return { fileChooserField, FileChooser }
  },
})
