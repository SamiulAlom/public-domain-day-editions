"""Inputs for the two validation phases."""
FAME_INPUT = 'outputs/validation_inputs/fame_audit_input.csv'
PUBLISHER_AUDIT = 'outputs/full/inputs/publisher_audit_input.json'
PUBLISHER_DICTIONARY = 'outputs/full/inputs/publisher_dictionary_input.json'
VALIDATION = 'outputs/full/validation'
CODED = f'{VALIDATION}/coded_audits_input.csv'
PILOTS = {sheet: f'{VALIDATION}/pilot_{sheet}.json'
          for sheet in ('renewal', 'work_links', 'edition_links', 'workyears')}
JOB = {
    'validation_phase': 'prepare',
    'sealed_root': 'audit_reference',
    'fame_audit_input': FAME_INPUT,
    'publisher_audit_input': PUBLISHER_AUDIT,
    'publisher_dictionary_input': PUBLISHER_DICTIONARY,
    'coded_audits_input': CODED,
    'pilot_inputs': PILOTS,
    'inputs': {
        FAME_INPUT: 'e5fb9ddfdda03faed7cfaafa6b1aa3897d3cb96bc24f521516e11af5fd0fe736',
        PUBLISHER_AUDIT: '378f2e5d9fdb9a61e11711e181c031b2feab4d3085ac142807e855e436a0f3ad',
        PUBLISHER_DICTIONARY: '3e94cde1af71954f409aa72ea75bf0af3cf432b2b08c6603626b26aeec3802db',
        CODED: '109914235926f151de491f348584ca07fc621e236d47f12620106e9d3add17c7',
        PILOTS['renewal']: '341eed4b5e50285916171fa952101cfe128315092291d6ec4f65d2d4ea8cf600',
        PILOTS['work_links']: '689aa0168188f8e7694a2fc80c35e5323938afc0ba72d5342827a52b3f9ba3d6',
        PILOTS['edition_links']: '491d54ea373b539ebbdef61eb7484ed80083a25e4b9e493f3291e827c153ad52',
        PILOTS['workyears']: '7f033891a8c41a02d7766de1f7564a5677e3f567dcd313a7d390f377d867326c',
    },
}
