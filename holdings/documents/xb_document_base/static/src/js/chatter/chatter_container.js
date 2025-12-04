/**@odoo-module*/

import { useBus } from "@web/core/utils/hooks";
// import  { ChatterContainer } from '@mail/components/chatter_container/chatter_container';
import { Chatter } from "@mail/core/web/chatter";

export class DocumentChatterContainer extends Chatter {
    /**
     * @override
    */
    setup() {
        super.setup()
        useBus(this.env.bus, "DOCUMENT_ACTION_MANAGER:UPDATE-CHATTER", (ev)=> {
            this.chatter.update({
                hasActivities: true,
                hasFollowers: true,
                hasMessageList: true,
                isAttachmentBoxVisibleInitially: true,
                threadId:ev.detail.res_id,
                threadModel: "document.document",
                webRecord: ev.detail.webRecord
            });
            this.chatter.refresh()
        })
        useBus(this.env.bus, "DOCUMENT_ACTION_MANAGER:REFRESH_CHATTER", () => {
            this.chatter.refresh()
        })
    }
}
