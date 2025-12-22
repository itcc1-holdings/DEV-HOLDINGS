/* @odoo-module */

import { DynamicRecordList } from "@web/model/relational_model/dynamic_record_list";
// import {DynamicRecordList} from "@web/views/relational_model";
import { patch } from '@web/core/utils/patch';
// import core from "web.core";
// import { useBus } from "@web/core/utils/hooks";


// patch(DynamicRecordList.prototype, {
//     _removeRecords(recordIds) {
//         super._removeRecords(recordIds);

//         this.env.bus.trigger("DOCUMENT_ACTION_MANAGER:DELETE-RECORD",{
//             webRecord: null
//         });
//     }
// });
