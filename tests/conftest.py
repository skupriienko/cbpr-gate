"""Shared fixtures for 5-tier SWIFT CBPR+ & EPC SEPA VoP test suite."""

from __future__ import annotations

VALID_PACS008_XML = """<?xml version="1.0" encoding="UTF-8"?>
<Document xmlns="urn:iso:std:iso:20022:tech:xsd:pacs.008.001.08">
  <FIToFICstmrCdtTrf>
    <GrpHdr>
      <MsgId>MSG-2026-CBPR-001</MsgId>
    </GrpHdr>
    <CdtTrfTxInf>
      <PmtId>
        <UETR>eb9a5c8e-2f1a-4b7d-9e3c-1234567890ab</UETR>
      </PmtId>
      <Dbtr>
        <Nm>Acme Logistics GmbH</Nm>
        <PstlAdr>
          <StrtNm>Mainzer Landstrasse</StrtNm>
          <TwnNm>Frankfurt am Main</TwnNm>
          <Ctry>DE</Ctry>
        </PstlAdr>
      </Dbtr>
      <DbtrAcct><Id><IBAN>DE89370400440532013000</IBAN></Id></DbtrAcct>
      <DbtrAgt><FinInstnId><BICFI>DEUTDEFFXXX</BICFI></FinInstnId></DbtrAgt>
      <Cdtr>
        <Nm>EuroParts SAS</Nm>
        <PstlAdr>
          <StrtNm>Rue de la Republique</StrtNm>
          <TwnNm>Lyon</TwnNm>
          <Ctry>FR</Ctry>
        </PstlAdr>
      </Cdtr>
      <CdtrAcct><Id><IBAN>FR1420041010050500013M02606</IBAN></Id></CdtrAcct>
      <CdtrAgt><FinInstnId><BICFI>BNPAFRPP</BICFI></FinInstnId></CdtrAgt>
    </CdtTrfTxInf>
  </FIToFICstmrCdtTrf>
</Document>
"""
