from config.settings import PLATFORM_NAME, BUILD_VERSION, COPYRIGHT
from Log.logger import logger
from config.result import Result

def print_banner():
    C = "\033[96m"; R = "\033[0m"
    art = f"""
{C}********************************** Platform INFO **************************************{R}
{C}                                                                                      {R}
{C}                          #####    #     #    #####                                  {R}
{C}                         #     #   ##   ##   #     #                                 {R}
{C}                         #         # # # #   #                                       {R}
{C}                          #####    #  #  #    #####                                  {R}
{C}                               #   #     #         #                                 {R}
{C}                               #   #     #         #                                 {R}
{C}                         #     #   #     #   #     #                                 {R}
{C}                          #####    #     #    #####                                  {R}
{C}                                                                                      {R}
{C}                                   Test Platform : {PLATFORM_NAME:<20}{R}
{C}                                   Build Version : {BUILD_VERSION:<20}{R}
{C}# {COPYRIGHT} #{R}
{C}****************************************************************************************{R}
"""
    for line in art.strip().splitlines():
        logger.info(line)

def print_summary_and_banner(all_results):
    C = "\033[96m"; R = "\033[0m"; G = "\033[92m"; Y = "\033[93m"; RED = "\033[91m"
    logger.info(f"{C}测试结果汇总：{R}")
    for cid, mod, status, msg, dur in all_results:
        if status == Result.PASS: color = G
        elif status in (Result.FAIL, Result.ERROR): color = RED
        elif status == Result.SKIP: color = Y
        else: color = R
        logger.info(f"{color}\t({cid}) {mod} ==> {status}    [耗时: {dur:.2f}s]{R}")

    has_fail = any(s in (Result.FAIL, Result.ERROR) for _,_,s,_,_ in all_results)
    bc = RED if has_fail else G
    banner = f"""
{bc}=========================================================================================={R}
{bc}                                  TEST COMPLETED                                  {R}
{bc}=========================================================================================={R}
"""
    if has_fail:
        banner += f"""
{bc}XXXXXXXXXXXXX           XXX                 XXXXXXXXXX       XXXXXX            {R}
{bc}XXXXXXXXXXXXX          XXXXX               XXXXXXXXXXXX     XXXXXXXX           {R}
{bc} XXX         XX        XXX XXX                 XXXX           XXXX             {R}
{bc} XXX                  XXX   XXX                XXXX           XXXX             {R}
{bc} XXX                 XXX     XXX               XXXX           XXXX             {R}
{bc} XXXXXXXXXXXX       XXXXXXXXXXXXX              XXXX           XXXX             {R}
{bc} XXXXXXXXXXXX      XXXXXXXXXXXXXXX             XXXX           XXXX             {R}
{bc} XXX              XXX           XXX            XXXX           XXXX             {R}
{bc} XXX             XXX             XXX           XXXX           XXXX        XX   {R}
{bc} XXX            XXX               XXX      XXXXXXXXXXXX     XXXXXXXXXXXXXXXX   {R}
{bc}XXXXXX        XXXX                 XXXX     XXXXXXXXXX       XXXXXXXXXXXXXX    {R}
{bc}=========================================================================================={R}
{bc}                                  TEST COMPLETED                                  {R}
{bc}=========================================================================================={R}
"""
    else:
        banner += f"""
{bc}PPPPPPPPP        AAAAAAAAA        SSSSSSSSS        SSSSSSSSS   {R}
{bc}PPPPPPPPPP      AAAAAAAAAAA      SSSSSSSSSSS      SSSSSSSSSSS  {R}
{bc}PPPP    PPPP    AAAA     AAAA    SSS      SSS    SSS      SSS  {R}
{bc}PPPP    PPPP   AAAA       AAAA   SSS             SSS           {R}
{bc}PPPP   PPPP    AAAA       AAAA    SSS             SSS          {R}
{bc}PPPPPPPPP     AAAAAAAAAAAAAAAAA     SSSSSSS         SSSSSSS      {R}
{bc}PPPP          AAAAAAAAAAAAAAAAA      SSSSSSSSS       SSSSSSSSS   {R}
{bc}PPPP          AAAA       AAAA            SSS             SSS  {R}
{bc}PPPP          AAAA       AAAA            SSS             SSS  {R}
{bc}PPPP          AAAA       AAAA   SSS      SSS    SSS      SSS  {R}
{bc}PPPP          AAAA       AAAA   SSSSSSSSSSS      SSSSSSSSSSS  {R}
{bc}PPPP          AAAA       AAAA    SSSSSSSSS        SSSSSSSSS   {R}
{bc}=========================================================================================={R}
{bc}                                  ALL TESTS PASSED                                {R}
{bc}=========================================================================================={R}
"""
    for line in banner.strip().splitlines():
        logger.info(line)