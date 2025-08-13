"""UI functions"""
def ui_title(message):
	print()
	print("===================================")
	print(message)
	print("-----------------------------------")

def ui_divider():
	print("-----------------------------------")

def ui_show_success(message):
	print('\n✅ {}'.format(message))

def ui_show_error(message):
	print('❌ {}'.format(message))

def ui_show_info(message):
	print('💡 {}'.format(message))
