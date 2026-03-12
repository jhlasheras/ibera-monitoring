import matplotlib
matplotlib.use('Agg')


import sys
sys.path.append('/home/spred/pno/python_tools/dev_ccma/')
import os
from src.processing.manage_sqlite import *
#from src.processing.manage_sqlite import plot_obname_rows
import argparse

choice_streams = ["IBERA1", "IBERA2", "IBERA3", "IBERA4", "AIB", "AIC", "AIBC_46h11op", "AIN"]

parser = argparse.ArgumentParser(description="Ejecuta el análisis CCMA para un stream de IBERA")
parser.add_argument("stream", choices=choice_streams, help="Stream a procesar")

parser.add_argument(
    "--from-parquet",
    action="store_true",
    help="Carga los parquets *_latest.parquet y solo genera plots (no lee sqlite)."
)

group = parser.add_mutually_exclusive_group()
group.add_argument("--only-sat", action="store_true", help="Genera solo plots de satélite.")
group.add_argument("--only-conv", action="store_true", help="Genera solo plots de convencional.")

args = parser.parse_args()

stream = args.stream
from_parquet = args.from_parquet
only_sat = args.only_sat
only_conv = args.only_conv

print(f"✅ Ejecutando análisis para stream {stream}")


def main():
    # Crear carpeta de salida si no existe
#    output_dir = '/home/spred/pno/test_monitoring/Figures_ccma'
    if 'IBERA' in stream:
        output_dir = '/home/spred/pn70/IBERA/test_monitoring'
        output_files_dir = 'home/spred/pno/test_monitoring/files/'
        plot_monthly = True
    else:
        output_dir = '/MASIVO/pno/monitoring_operacional/figures/'
        output_files_dir = '/MASIVO/pno/monitoring_operacional/files/'
        plot_monthly = False

    os.makedirs(output_dir, exist_ok=True)    
    os.makedirs(output_files_dir, exist_ok=True)
    
    conv_parq = f"{output_files_dir}/ccma_postproc_conv_{stream}_latest.parquet"
    sat_parq  = f"{output_files_dir}/ccma_postproc_sat_{stream}_latest.parquet"

    if from_parquet:
        print("📦 Modo --from-parquet (no se leen sqlite)")
        if not only_sat:
            if not os.path.exists(conv_parq):
                raise FileNotFoundError(f"No existe parquet conv: {conv_parq}")
            df_conv = pd.read_parquet(conv_parq)
            df_conv["dtg"] = pd.to_datetime(df_conv["dtg"])
        else:
            df_conv = None

        if not only_conv:
            if not os.path.exists(sat_parq):
                raise FileNotFoundError(f"No existe parquet sat: {sat_parq}")
            df_sat = pd.read_parquet(sat_parq)
            df_sat["dtg"] = pd.to_datetime(df_sat["dtg"])
        else:
            df_sat = None

    else:
        if 'IBERA' in stream:
            BASE_DIR = F"/MASIVO/pharmonie/ibera_obsmon/{stream}/extract/ccma"
            EXPLICIT_FILES = None
        elif stream == "AIBC_46h11op":
            BASE_DIR = f"/MASIVO/harmonie/op_obsmon/{stream}/extract/ccma"
            EXPLICIT_FILES = sorted(glob.glob(f"/MASIVO/pharmonie/op_obsmon/{stream}/extract/ccma/202[4-9]*/ccma.db"))
        else:
            BASE_DIR = f"/MASIVO/harmonie/op_obsmon/{stream}/extract/ccma"
            EXPLICIT_FILES = sorted(glob.glob(f"/MASIVO/harmonie/op_obsmon/{stream}/extract/ccma/202[4-9]*/ccma.db"))

        print("🗄️ Leyendo sqlite CCMA...")
#        df_conv, df_sat = load_all_ccma(BASE_DIR, explicit_files=EXPLICIT_FILES)
        df_conv, df_sat = load_all_ccma_incremental( base_dir=BASE_DIR, explicit_files=EXPLICIT_FILES, 
            cache_dir=output_files_dir,  # donde guardas parquets
            tag=stream  # o el stream
        )

        if only_sat:
            df_conv = None
        if only_conv:
            df_sat = None

    if stream == 'IBERA2':
        df_conv = df_conv[df_conv.dtg > datetime(1999,1,1)].reset_index(drop=True)
        df_sat = df_sat[df_sat.dtg > datetime(1999,1,1)].reset_index(drop=True)
    # Media móvil de 24h para nobs y bias ponderado
  #  df_run = add_running_stats(df_conv, window="24h", weighted_bias=True, nobs_mode="mean")
  
    # SYNOP
    if df_conv is not None:

        vars = ['synop', 'temp', 'aircraft']
        for v in vars:
            try:
                figname = F'{output_dir}/bias_{v}_{stream}_latest.png'
                plot_obname_rows(df_conv, obname=v, window="24h", weighted_bias=True, nobs_mode="mean", fill_obs=True, output_fig=figname)
            

                df = df_conv.copy()
                for year in sorted(df['dtg'].dt.year.unique()):
                    df_year = df[df['dtg'].dt.year == year]
                    output_dir_year = F"{output_dir}/{stream}/{year}"
                    os.makedirs(output_dir_year, exist_ok=True)

                    if plot_monthly == True:
                        for month in sorted(df_year['dtg'].dt.month.unique()):
                            df_month = df_year[df_year['dtg'].dt.month == month]

                            figname = F'{output_dir_year}/bias_{v}_{year}{month:02d}.png'
                            plot_obname_rows(df_month, obname=v, window="24h", weighted_bias=True, nobs_mode="mean", fill_obs=True, output_fig=figname)
                        
                    if not from_parquet:
                        df_year.to_parquet(F'{output_files_dir}/ccma_postproc_conv_{stream}_{year}.parquet', index=False)            
            except:
                print(F"Error: No data for {v}")
                continue
        if not from_parquet:
            df.to_parquet(F'{output_files_dir}/ccma_postproc_conv_{stream}_latest.parquet', index=False)

        print("\n🎉 Process completed correctly!")


    # SATELLITE
    if df_sat is not None:

        nobs = df_sat.groupby(by=['obname', 'satname','level'])['nobs_total_sum'].sum()
        nobs = nobs[nobs>0]
        sat_list = sorted([s for s in nobs.index.get_level_values('satname').unique() if pd.notna(s)])

        df = df_sat.copy()

        if stream == 'AIC':
            time_window = '120h'
            min_periods = 2
        else:
            time_window = '24h'
            min_periods = 2

        for sat in sat_list:
            # IASI CO2
            figname = F'{output_dir}/bias_iasi_co2_{sat}_{stream}_latest.png'
            plot_sat_instrument(df, obname="iasi", satname=sat, levels=[38,205,386,389], window=time_window, nobs_mode="sum", 
                            min_periods=min_periods, left_metric="fg_bias", fill_obs=True, add_title='  C02 levels', output_fig=figname)
            
            # IASI H2O
            figname = F'{output_dir}/bias_iasi_h2o_{sat}_{stream}_latest.png'
            plot_sat_instrument(df, obname="iasi", satname=sat, levels=[2701,3098,3309,3438], window=time_window, nobs_mode="sum", 
                            min_periods=min_periods, left_metric="fg_bias", fill_obs=True, add_title='  H2O levels', output_fig=figname)

            # SEVIRI
            figname = F'{output_dir}/bias_seviri_{sat}_{stream}_latest.png'
            plot_sat_instrument(df, obname="seviri", satname=sat, levels=[2,3], window=time_window, nobs_mode="sum", 
                            min_periods=min_periods, left_metric="fg_bias", fill_obs=True, output_fig=figname)

            # AMSUA
            figname = F'{output_dir}/bias_amsua_{sat}_{stream}_latest.png'
            plot_sat_instrument(df, obname="amsua", satname=sat, levels=[6,7,8,9], window=time_window, nobs_mode="sum", 
                            min_periods=min_periods, left_metric="fg_bias", fill_obs=True, output_fig=figname)

            # AMSUB
            figname = F'{output_dir}/bias_amsub_{sat}_{stream}_latest.png'
            plot_sat_instrument(df, obname="amsub", satname=sat, levels=[3,4,5], window=time_window, nobs_mode="sum", 
                            min_periods=min_periods, left_metric="fg_bias", fill_obs=True, output_fig=figname)

            # MHS
            figname = F'{output_dir}/bias_mhs_{sat}_{stream}_latest.png'
            plot_sat_instrument(df, obname="mhs", satname=sat, levels=[3,4,5], window=time_window, nobs_mode="sum", 
                            min_periods=min_periods, left_metric="fg_bias", fill_obs=True, output_fig=figname)

            # SCATT
            figname = F'{output_dir}/bias_scatt_{sat}_{stream}_latest.png'
            plot_sat_instrument(df, obname="scatt", satname=sat, window=time_window, nobs_mode="sum", var_filter=['u10m', 'v10m'],
                            min_periods=min_periods, left_metric="fg_bias", fill_obs=True, output_fig=figname)


            # ATMS TEMP
            figname = F'{output_dir}/bias_atms_temp_{sat}_{stream}_latest.png'
            plot_sat_instrument(df, obname="atms", satname=sat, levels=[7,8,9,10], window=time_window, nobs_mode="sum", 
                            min_periods=min_periods, left_metric="fg_bias", fill_obs=True, add_title='  Temp. levels', output_fig=figname)

            # ATMS HUMIDITY
            figname = F'{output_dir}/bias_atms_humidity_{sat}_{stream}_latest.png'
            plot_sat_instrument(df, obname="atms", satname=sat, levels=[19,20,21,22], window=time_window, nobs_mode="sum", 
                            min_periods=min_periods, left_metric="fg_bias", fill_obs=True, add_title='  Humid. levels', output_fig=figname)


            # CRIS CO2
            figname = F'{output_dir}/bias_cris_co2_{sat}_{stream}_latest.png'
            plot_sat_instrument(df, obname="cris", satname=sat, levels=[82,100,138,195], window=time_window, nobs_mode="sum", 
                            min_periods=min_periods, left_metric="fg_bias", fill_obs=True, add_title='  C02 levels', output_fig=figname)

            # CRIS H2O
            figname = F'{output_dir}/bias_cris_h2o_{sat}_{stream}_latest.png'
            plot_sat_instrument(df, obname="cris", satname=sat, levels=[898,988,1053,1205], window=time_window, nobs_mode="sum", 
                            min_periods=min_periods, left_metric="fg_bias", fill_obs=True, add_title='  H2O levels', output_fig=figname)


            # MWHS2
            figname = F'{output_dir}/bias_mwhs_{sat}_{stream}_latest.png'
            plot_sat_instrument(df, obname="mwhs2", satname=sat, levels=[11,12,13,14], window=time_window, nobs_mode="sum", 
                            min_periods=min_periods, left_metric="fg_bias", fill_obs=True, output_fig=figname)

            # SEVB
            figname = F'{output_dir}/bias_sevb_{sat}_{stream}_latest.png'
            plot_sat_instrument(df, obname="sevb", satname=sat, levels=[2,3], window=time_window, nobs_mode="sum", 
                            min_periods=min_periods, left_metric="fg_bias", fill_obs=True, output_fig=figname)



        for year in sorted(df['dtg'].dt.year.unique()):
            df_year = df[df['dtg'].dt.year == year]
        
            # for month in sorted(df_year['dtg'].dt.month.unique()):
                # df_month = df_year[df_year['dtg'].dt.month == month]

                # figname = F'{output_dir_year}/bias_{v}_{year}{month:02d}.png'
            # plot_obname_rows(df_month, obname=v, window="24h", weighted_bias=True, nobs_mode="mean", fill_obs=True, output_fig=figname)

            if not from_parquet:
                df_year.to_parquet(F'{output_files_dir}/ccma_postproc_sat_{stream}_{year}.parquet', index=False)            

        if not from_parquet:
            df.to_parquet(F'{output_files_dir}/ccma_postproc_sat_{stream}_latest.parquet', index=False)

        print("\n🎉 Process completed correctly!")



if __name__ == "__main__":
    main()
