from odoo import models, fields, api

class SendEmailWizard(models.TransientModel):
    _name = 'send.email.wizard'
    _description = 'Custom Email Sending Wizard'

    res_id = fields.Integer()
    res_model = fields.Char()

    email_to = fields.Char("To", required=True)
    email_cc = fields.Char("CC")
    email_bcc = fields.Char("BCC")

    subject = fields.Char("Subject", required=True)
    body = fields.Html("Body")

    template_id = fields.Many2one(
        'mail.template',
        string="Template",
        domain="[('model', '=', res_model)]"
    )

    attachment_ids = fields.Many2many(
        'ir.attachment',
        'wizard_attachment_rel',
        'wizard_id',
        'attachment_id',
        string="Attachments",
    )

    def _generate_default_body(self):
        record = self.env[self.res_model].browse(self.res_id)

        sender = record.create_uid.name or ""
        company = record.company_id.name or ""
        code = record.code or record.internal_code or ""
        tag_names = ", ".join(record.tag_ids.mapped("name"))
        date_issued = record.date_issued or ""
        receivers = ", ".join(record.receiver_ids.mapped("name"))
        receiver_depts = ", ".join(record.receiver_department_ids.mapped("name"))

        body = f"""
    <p>Kính gửi Quý đơn vị,</p>

    <p>Tôi là <strong>{sender}</strong>, đại diện cho <strong>{company}</strong>.</p>

    <p>Xin gửi đến Quý đơn vị văn bản số <strong>{code}</strong>, thuộc thẻ phân loại 
    <strong>{tag_names}</strong>, được phát hành vào ngày <strong>{date_issued}</strong>.</p>

    <p>Văn bản được đính kèm trong email này để Quý đơn vị xem xét và thực hiện theo nội dung liên quan.</p>

    <p>Trân trọng cảm ơn và kính chúc Quý đơn vị một ngày làm việc hiệu quả.</p>

    <p>
    Trân trọng,<br/>
    <strong>{sender}</strong><br/>
    {receivers}<br/>
    {receiver_depts}<br/>
    {company}
    </p>
    """
        return body.strip()
    
    @api.onchange('template_id')
    def _onchange_template(self):
        if self.template_id:
            values = self.template_id.generate_email(self.res_id)
            self.subject = values.get('subject') or self.subject
            self.body = values.get('body_html') or self.body
            self.email_to = values.get('email_to') or self.email_to
    
    @api.model
    def default_get(self, fields):
        res = super().default_get(fields)

        if res.get("res_id") and res.get("res_model"):
            wizard = self.env[self._name].new(res)

            res["body"] = wizard._generate_default_body()

        return res

    @api.onchange('template_id')
    def _onchange_template(self):
        if self.template_id and self.res_id and self.res_model:
            template = self.template_id
            record = self.env[self.res_model].browse(self.res_id)
            subject = template._render_field('subject', [record.id], compute_lang=True)[record.id]
            body_html = template._render_field('body_html', [record.id], compute_lang=True)[record.id]
            email_to = template._render_field('email_to', [record.id], compute_lang=True)[record.id]
            self.subject = subject or self.subject
            self.body = body_html or self.body
            self.email_to = email_to or self.email_to

    def action_send(self):
        mail_values = {
            'subject': self.subject,
            'email_from': self.env.user.email_formatted,
            'email_to': self.email_to,
            'body_html': self.body,
            'reply_to': self.env.user.email_formatted,
            # Nếu muốn log:
            # 'model': self.model,
            # 'res_id': self.res_id,
        }
        mail = self.env['mail.mail'].create(mail_values)
        mail.send()

