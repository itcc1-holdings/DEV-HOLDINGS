/** @odoo-module */

import { Component } from "@odoo/owl";
import { HotkeyCommandItem } from "@web/core/commands/default_providers";

export class DocumentCommand extends Component {}
DocumentCommand.template = 'DocumentCommandTemplate';

// Advanced search command
export class DocumentExtraCommand extends HotkeyCommandItem {}
DocumentExtraCommand.template = 'DocumentExtraCommandTemplate';
