import unittest
import pandas as pd
from engine import parse_excel

class TestEngine(unittest.TestCase):
    def test_parse_excel(self):
        # We test against the mock data that perfectly mimics the E-REDES Excel with metadata
        file_path = "testdata/mock_data.xlsx"
        try:
            df = parse_excel(file_path)
        except Exception as e:
            self.fail(f"parse_excel raised Exception unexpectedly: {e}")
            
        # 1. Ensure the dataframe actually loaded something
        self.assertFalse(df.empty, "The returned DataFrame should not be empty.")
        
        # 2. Check that all expected schema columns are present
        expected_cols = ['CPE', 'Canal', 'Date', 'Time_HHMM', 'Value', 'Status', 'Datetime']
        for col in expected_cols:
            self.assertIn(col, df.columns, f"Missing expected column: {col}")
            
        # 3. Ensure CPE was successfully parsed (prioritizing the 'Contador' row column data or metadata)
        self.assertEqual(df['CPE'].iloc[0], 'PT1234567890123456XY', "CPE metadata was not successfully grabbed.")
        
        # 4. Ensure we correctly isolated and melted the metric columns into Canals
        unique_canals = df['Canal'].unique()
        self.assertGreater(len(unique_canals), 0, "No Canals (metrics) found after parsing.")
        self.assertIn("Consumo medido (kW)", unique_canals, "Failed to melt 'Consumo medido (kW)' into Canal.")
        
        # 5. Make sure 'Data' and 'Hora' didn't end up as Canals
        forbidden_canals = ['Data', 'Hora', 'Contador', 'Datetime']
        for fc in forbidden_canals:
            self.assertNotIn(fc, unique_canals, f"{fc} was incorrectly melted into a Canal!")
            
        # 6. Verify parsing values
        val = df[(df['Canal'] == 'Consumo medido (kW)') & (df['Time_HHMM'] == '0015')]['Value'].iloc[0]
        self.assertEqual(val, 0.12, "Parsed value does not match expected mocked value.")

if __name__ == '__main__':
    unittest.main()
