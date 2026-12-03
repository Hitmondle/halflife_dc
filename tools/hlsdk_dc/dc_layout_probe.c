/* Compiled by tools/hlsdk_dc/probe_layout.py with the DC engine headers and HLDC_MODS=1: the SH-4
 * compiler's own sizes and offsets of the engine<->game boundary types, read back from the listing. */
#include "quakedef.h"
#include "progs.h"
#include "studio.h"

int probe_sizeof_edict = sizeof(edict_t);
int probe_sizeof_entvars = sizeof(entvars_t);
int probe_sizeof_entity_state = sizeof(entity_state_t);
int probe_sizeof_link = sizeof(link_t);
int probe_off_free = (int)&((edict_t *)0)->free;
int probe_off_serialnumber = (int)&((edict_t *)0)->serialnumber;
int probe_off_area = (int)&((edict_t *)0)->area;
int probe_off_baseline = (int)&((edict_t *)0)->baseline;
int probe_off_freetime = (int)&((edict_t *)0)->freetime;
int probe_off_private = (int)&((edict_t *)0)->pvPrivateData;
int probe_off_v = (int)&((edict_t *)0)->v;
int probe_sizeof_globalvars = sizeof(globalvars_t);
int probe_sizeof_new_dll_functions = sizeof(NEW_DLL_FUNCTIONS);
int probe_sizeof_traceresult = sizeof(TraceResult);
int probe_sizeof_keyvaluedata = sizeof(KeyValueData);
int probe_sizeof_saverestoredata = sizeof(SAVERESTOREDATA);
int probe_sizeof_typedescription = sizeof(TYPEDESCRIPTION);
int probe_sizeof_studiohdr = sizeof(studiohdr_t);
int probe_sizeof_mstudioseqdesc = sizeof(mstudioseqdesc_t);
