define(['backbone'], function(Backbone) {

	return Backbone.Model.extend({
		idAttribute: 'name',
		urlRoot: '/server/setting',
	})

})