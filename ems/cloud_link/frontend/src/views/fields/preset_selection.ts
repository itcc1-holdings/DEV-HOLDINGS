import { logger } from '@/log'
import { define } from 'odoo-typescript/17.0'

const TAG = 'preset_selection'

define({
  name: '@cloud_link/views/fields/preset_selection',
  deps: {
    selection: '@web/views/fields/selection/selection_field',
    reg: '@web/core/registry',
    i18n: '@web/core/l10n/translation',
  },
  factory({ selection, reg, i18n }) {
    const { SelectionField } = selection
    const { registry } = reg
    const { _t } = i18n

    class PresetSelection extends SelectionField {
      /**
       * @override https://github.com/odoo/odoo/blob/2a2c76a02835578b9edcd73a7cff88a5bab2576e/addons/web/static/src/views/fields/selection/selection_field.js#L70
       */
      onChange(ev: Event): void {
        logger?.debug(this)
        const value = JSON.parse(ev.target?.value)
        if (value === false) {
          this.props.record.update({
            dir: '/',
            domain: '[]',
          })
        } else if (typeof value === 'string') {
          try {
            const preset = JSON.parse(value)
            logger?.debug(TAG, preset)
            if (typeof preset.domain !== 'string') {
              preset.domain = JSON.stringify(preset.domain)
            }
            this.props.record.update(preset)
          } catch (err) {
            console.error('Failed to apply preset')
            this.props.record.update({
              preset: false,
            })
          }
        }
        super.onChange(ev)
      }
    }

    const presetSelectionField = {
      component: PresetSelection,
      displayName: _t('Preset Selection'),
      supportedTypes: ['selection'],
      isEmpty: (record: any, fieldName: string) => record.data[fieldName] === false,
      extractProps({ attrs }: { attrs: any }, dynamicInfo: any) {
        const props = {
          autosave: false,
          placeholder: attrs.placeholder,
          required: dynamicInfo.required,
          domain: dynamicInfo.domain(),
        }
        return props
      },
    }

    registry.category('fields').add('ab_preset_selection', presetSelectionField)

    return { PresetSelection }
  },
})
