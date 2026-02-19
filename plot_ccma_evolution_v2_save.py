import matplotlib
matplotlib.use('Agg')


import sys
sys.path.append('/home/spred/pno/python_tools/dev_ccma/')
import os

from src.processing.manage_sqlite_v2 import *
from src.processing.manage_sqlite import plot_obname_rows
import argparse

parser = argparse.ArgumentParser(description="Ejecuta el análisis CCMA para un stream de IBERA")
parser.add_argument("stream", choices=["IBERA1", "IBERA2", "IBERA3"], help="Stream a procesar")
args = parser.parse_args()

stream = args.stream
print(f"✅ Ejecutando análisis para stream {stream}")


def main():
    # Crear carpeta de salida si no existe
#    output_dir = '/home/spred/pno/test_monitoring/Figures_ccma'
    output_dir = '/home/spred/pn70/IBERA/test_monitoring'
    os.makedirs(output_dir, exist_ok=True)
    
    BASE_DIR = F"/MASIVO/pharmonie/ibera_obsmon/{stream}/extract/ccma"
    # Load all dates
    df_conv, df_sat = load_all_ccma(BASE_DIR, explicit_files=EXPLICIT_FILES)

    if stream == 'IBERA2':
        df_conv = df_conv[df_conv.dtg > datetime(1999,1,1)].reset_index(drop=True)
        df_sat = df_sat[df_sat.dtg > datetime(1999,1,1)].reset_index(drop=True)
    # Media móvil de 24h para nobs y bias ponderado
  #  df_run = add_running_stats(df_conv, window="24h", weighted_bias=True, nobs_mode="mean")
  
    # SYNOP
    vars = ['synop', 'temp', 'aircraft']
    for v in vars:
        try:
            figname = F'{output_dir}/bias_{v}_{stream}_latest.png'
            plot_obname_rows(df_conv, obname=v, window="24h", weighted_bias=True, nobs_mode="mean", fill_obs=True, output_fig=figname)
        

            df = df_conv.copy()
            for year in sorted(df['dtg'].dt.year.unique()):
                df_year = df[df['dtg'].dt.year == year]
                output_dir_year = F"{output_dir}/{year}"
                os.makedirs(output_dir_year, exist_ok=True)

                for month in sorted(df_year['dtg'].dt.month.unique()):
                    df_month = df_year[df_year['dtg'].dt.month == month]

                    figname = F'{output_dir_year}/bias_{v}_{year}{month:02d}.png'
                    plot_obname_rows(df_month, obname=v, window="24h", weighted_bias=True, nobs_mode="mean", fill_obs=True, output_fig=figname)
    
                df_year.to_parquet(F'/home/spred/pno/test_monitoring/files/ccma_postproc_conv_{year}.parquet', index=False)            
        except:
            print(F"Error: No data for {v}")
            continue

    df.to_parquet(F'/home/spred/pno/test_monitoring/files/ccma_postproc_conv_{stream}_latest.parquet', index=False)

    print("\n🎉 Process completed correctly!")


    # SATELLITE

    nobs = df_sat.groupby(by=['obname', 'satname','level'])['nobs_total_sum'].sum()
    nobs = nobs[nobs>0]
    sat_list = sorted([s for s in nobs.index.get_level_values('satname').unique() if pd.notna(s)])

    df = df_sat.copy()

    for sat in sat_list:
        # IASI CO2
        figname = F'{output_dir}/bias_iasi_co2_{sat}_{stream}_latest.png'
        plot_sat_instrument(df, obname="iasi", satname=sat, levels=[38,205,386,389], window="24h", nobs_mode="sum", 
                        min_periods=2, left_metric="fg_bias", fill_obs=True, add_title='  C02 levels', output_fig=figname)
        
        # IASI H2O
        figname = F'{output_dir}/bias_iasi_h2o_{sat}_{stream}_latest.png'
        plot_sat_instrument(df, obname="iasi", satname=sat, levels=[2701,3098,3309,3438], window="24h", nobs_mode="sum", 
                        min_periods=2, left_metric="fg_bias", fill_obs=True, add_title='  H2O levels', output_fig=figname)

        # SEVIRI
        figname = F'{output_dir}/bias_seviri_{sat}_{stream}_latest.png'
        plot_sat_instrument(df, obname="seviri", satname=sat, levels=[2,3], window="24h", nobs_mode="sum", 
                        min_periods=2, left_metric="fg_bias", fill_obs=True, output_fig=figname)

        # AMSUA
        figname = F'{output_dir}/bias_amsua_{sat}_{stream}_latest.png'
        plot_sat_instrument(df, obname="amsua", satname=sat, levels=[6,7,8,9], window="24h", nobs_mode="sum", 
                        min_periods=2, left_metric="fg_bias", fill_obs=True, output_fig=figname)

        # AMSUB
        figname = F'{output_dir}/bias_amsub_{sat}_{stream}_latest.png'
        plot_sat_instrument(df, obname="amsub", satname=sat, levels=[3,4,5], window="24h", nobs_mode="sum", 
                        min_periods=2, left_metric="fg_bias", fill_obs=True, output_fig=figname)

        # MHS
        figname = F'{output_dir}/bias_mhs_{sat}_{stream}_latest.png'
        plot_sat_instrument(df, obname="mhs", satname=sat, levels=[3,4,5], window="24h", nobs_mode="sum", 
                        min_periods=2, left_metric="fg_bias", fill_obs=True, output_fig=figname)

        # SCATT
        figname = F'{output_dir}/bias_scatt_{sat}_{stream}_latest.png'
        plot_sat_instrument(df, obname="scatt", satname=sat, window="24h", nobs_mode="sum", var_filter=['u10m', 'v10m'],
                        min_periods=2, left_metric="fg_bias", fill_obs=True, output_fig=figname)
        

 
        
    for year in sorted(df['dtg'].dt.year.unique()):
        df_year = df[df['dtg'].dt.year == year]
       
        # for month in sorted(df_year['dtg'].dt.month.unique()):
            # df_month = df_year[df_year['dtg'].dt.month == month]

            # figname = F'{output_dir_year}/bias_{v}_{year}{month:02d}.png'
        # plot_obname_rows(df_month, obname=v, window="24h", weighted_bias=True, nobs_mode="mean", fill_obs=True, output_fig=figname)

        df_year.to_parquet(F'/home/spred/pno/test_monitoring/files/ccma_postproc_sat_{year}.parquet', index=False)            


    df.to_parquet(F'/home/spred/pno/test_monitoring/files/ccma_postproc_sat_{stream}_latest.parquet', index=False)

    print("\n🎉 Process completed correctly!")



if __name__ == "__main__":
    main()
